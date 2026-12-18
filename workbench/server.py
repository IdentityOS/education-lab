"""Local HTTP server and browser interface for the IEL research workbench.

Every control calls a real API endpoint.  Scientific execution happens in
subprocess workers managed by ``LabManager``; the server never synthesizes
result values.  Legacy v1 endpoints remain available for existing scripts.
"""
from __future__ import annotations

import json
import mimetypes
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import registry
from .lab import LabManager, WorkbenchError
from .runner import REPO, RUNS
from .util import read_json

STATIC = Path(__file__).resolve().parent / "static"
INDEX = STATIC / "index.html"


class Handler(BaseHTTPRequestHandler):
    server_version = "IELWorkbench/2"

    @property
    def manager(self) -> LabManager:
        return self.server.manager  # type: ignore[attr-defined]

    def log_message(self, fmt, *args):  # keep logs compact in local use
        return

    def _send(self, code: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, value) -> None:
        self._send(code, json.dumps(value, sort_keys=True).encode("utf-8"), "application/json; charset=utf-8")

    def _error(self, exc: Exception) -> None:
        if isinstance(exc, WorkbenchError):
            self._json(exc.status, {"error": str(exc), "code": exc.code})
        elif isinstance(exc, (ValueError, KeyError, TypeError)):
            self._json(400, {"error": str(exc), "code": "bad_request"})
        else:
            self._json(500, {"error": f"{type(exc).__name__}: {exc}", "code": "internal_error"})

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 2_000_000:
            raise WorkbenchError("request body too large", 413, "too_large")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception as exc:
            raise WorkbenchError("invalid JSON body", 400, "invalid_json") from exc

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path in ("/", "/index.html"):
                self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
                return
            if path == "/api/health":
                self._json(200, self.manager.doctor())
                return
            if path == "/api/plugins":
                reg = self.manager.plugins()
                self._json(200, {"plugins": reg.list(), "errors": list(reg.errors)})
                return
            if path == "/api/experiments":
                self._json(200, {"experiments": self.manager.list_experiments()})
                return
            if path.startswith("/api/experiments/"):
                parts = path.split("/")
                if len(parts) == 4:
                    self._json(200, self.manager.get_experiment(unquote(parts[3])))
                    return
            if path == "/api/jobs":
                self._json(200, {"jobs": self.manager.list_jobs()})
                return
            if path == "/api/compare":
                a = (query.get("a") or [""])[0]
                b = (query.get("b") or [""])[0]
                if not a or not b:
                    raise WorkbenchError("query parameters a and b are required")
                self._json(200, self.manager.compare_jobs(a, b))
                return
            if path.startswith("/api/jobs/"):
                parts = path.split("/")
                if len(parts) >= 4:
                    job_id = unquote(parts[3])
                    if len(parts) == 4:
                        self._json(200, self.manager.inspect_job(job_id))
                        return
                    action = parts[4]
                    if action == "logs":
                        offset = int((query.get("offset") or ["0"])[0])
                        self._json(200, self.manager.job_logs(job_id, offset))
                        return
                    if action == "verify":
                        self._json(200, self.manager.verify_job(job_id))
                        return
                    if action == "file":
                        rel = (query.get("path") or [""])[0]
                        target = self.manager.job_file(job_id, rel)
                        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
                        self._send(200, target.read_bytes(), ctype)
                        return
            # Legacy v1 endpoints -------------------------------------------------
            if path == "/api/registry":
                self._json(200, registry.load())
                return
            if path == "/api/runs":
                rows = []
                if RUNS.exists():
                    for d in sorted(RUNS.iterdir(), reverse=True):
                        m = d / "manifest.json"
                        if m.exists():
                            data = read_json(m)
                            rows.append({"run_id": d.name, "experiment_id": data.get("experiment_id"),
                                         "status": data.get("status")})
                self._json(200, rows)
                return
            if path.startswith("/runs/"):
                rel = unquote(path[len("/runs/"):])
                target = (RUNS / rel).resolve()
                if RUNS.resolve() not in target.parents or not target.is_file():
                    self._send(404, b"not found", "text/plain")
                    return
                ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
                self._send(200, target.read_bytes(), ctype)
                return
            self._send(404, b"not found", "text/plain")
        except Exception as exc:
            self._error(exc)

    def do_PUT(self):
        path = urlparse(self.path).path
        try:
            parts = path.split("/")
            if len(parts) == 5 and parts[1:3] == ["api", "experiments"] and parts[4] == "draft":
                body = self._body()
                self._json(200, self.manager.update_draft(unquote(parts[3]), body))
                return
            self._send(404, b"not found", "text/plain")
        except Exception as exc:
            self._error(exc)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            parts = path.split("/")
            if path == "/api/experiments":
                self._json(201, self.manager.create_experiment(self._body()))
                return
            if len(parts) == 5 and parts[1:3] == ["api", "experiments"] and parts[4] == "freeze":
                self._json(200, self.manager.freeze_experiment(unquote(parts[3])))
                return
            if path == "/api/jobs":
                self._json(202, self.manager.create_job(self._body()))
                return
            if len(parts) == 5 and parts[1:3] == ["api", "jobs"]:
                job_id = unquote(parts[3])
                action = parts[4]
                if action == "cancel":
                    self._json(200, self.manager.cancel_job(job_id))
                    return
                if action == "reproduce":
                    self._json(202, self.manager.reproduce_job(job_id))
                    return
                if action == "export":
                    body = self._body()
                    out = body.get("out") if isinstance(body, dict) else None
                    self._json(200, self.manager.export_job(job_id, out))
                    return
            if path == "/api/compare":
                body = self._body()
                self._json(200, self.manager.compare_jobs(str(body.get("a")), str(body.get("b"))))
                return
            # Legacy v1 endpoint: run an archived-registry experiment through CLI.
            if path == "/api/run":
                body = self._body()
                experiment = body.get("experiment_id")
                if not experiment:
                    raise WorkbenchError("experiment_id required")
                cmd = [sys.executable, "-m", "workbench", "run", "--experiment", experiment]
                data_dir = body.get("data_dir")
                if data_dir:
                    cmd.extend(["--data-dir", data_dir])
                proc = subprocess.run(cmd, cwd=str(REPO), text=True, capture_output=True, timeout=1200)
                payload = {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
                self._json(200 if proc.returncode == 0 else 500, payload)
                return
            self._send(404, b"not found", "text/plain")
        except Exception as exc:
            self._error(exc)


def create_server(host: str = "127.0.0.1", port: int = 8765,
                  manager: LabManager | None = None) -> ThreadingHTTPServer:
    manager = manager or LabManager()
    manager.recover_jobs()
    server = ThreadingHTTPServer((host, port), Handler)
    server.manager = manager  # type: ignore[attr-defined]
    return server


def serve(host: str = "127.0.0.1", port: int = 8765, manager: LabManager | None = None):
    server = create_server(host, port, manager)
    host, port = server.server_address[:2]
    print(f"IEL Research Workbench: http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
