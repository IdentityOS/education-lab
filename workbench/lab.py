"""Local-first experiment and job management for the research platform.

The manager owns the durable filesystem state, launches each frozen study in a
separate Python process, streams structured progress logs, supports cancellation
and recovery, verifies artifact integrity, exports packages and starts
reproduction runs.  It never fabricates scientific results: status and outputs
come only from the worker process and its hashed artifacts.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import registry as legacy_registry
from .extensions import PluginContractError, discover_plugins, validate_plugin_manifest
from .runs import atomic_write_json, atomic_write_text, scientific_diff_keys, scientific_result_copy, scientific_result_sha256, tree_digest
from .util import package_versions, read_json, sha256_file, write_json

REPO = Path(__file__).resolve().parents[1]
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$")
JOB_FORMAT = "iel.workbench.job.v1"
EXPERIMENT_FORMAT = "iel.workbench.experiment.v1"
ACTIVE_STATUSES = {"queued", "running"}
JOB_KEYS = ("id", "experiment_id", "plugin_id", "study_id", "split", "title",
            "kind", "reproduce_of", "options")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def default_home() -> Path:
    env = os.environ.get("IEL_WORKBENCH_HOME")
    if env:
        return Path(env).expanduser().resolve()
    return Path.home() / ".local" / "share" / "iel-workbench"


def _safe_child(base: Path, name: str) -> Path:
    if not ID_RE.fullmatch(str(name or "")):
        raise ValueError("identifier must match [A-Za-z0-9][A-Za-z0-9._-]{1,63}")
    return base / name


def _pid_alive(pid: Any) -> bool:
    if type(pid) is not int or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    # A zombie still answers kill(0); check /proc state when available.
    stat = Path(f"/proc/{pid}/stat")
    try:
        fields = stat.read_text(encoding="utf-8").split()
        if len(fields) > 2 and fields[2] == "Z":
            return False
    except OSError:
        pass
    return True


def _worker_env(plugin_path: str | None = None) -> dict[str, str]:
    env = dict(os.environ)
    parts = [str(REPO)]
    # A user can point at a pinned checkout explicitly.  Otherwise inherit an
    # existing PYTHONPATH (e.g. CI/native setup); never install or clone silently.
    extra = env.get("IEL_NATIVE_SDK_DIR")
    if extra:
        parts.append(str(Path(extra).expanduser()))
    old = env.get("PYTHONPATH")
    if old:
        parts.append(old)
    env["PYTHONPATH"] = os.pathsep.join(parts)
    if plugin_path:
        env["IEL_PLUGIN_PATH"] = str(plugin_path)
    env.setdefault("OPENBLAS_NUM_THREADS", "1")
    env.setdefault("OMP_NUM_THREADS", "1")
    return env


class WorkbenchError(ValueError):
    """Domain error with a stable HTTP-friendly code."""

    def __init__(self, message: str, status: int = 400, code: str = "bad_request"):
        super().__init__(message)
        self.status = status
        self.code = code


class LabManager:
    def __init__(self, home: Path | str | None = None, plugin_path: str | None = None):
        self.home = Path(home).expanduser().resolve() if home else default_home()
        self.plugin_path = plugin_path
        self.experiments_dir = self.home / "experiments"
        self.jobs_dir = self.home / "jobs"
        self.exports_dir = self.home / "exports"
        self._lock = threading.RLock()
        self._procs: dict[str, subprocess.Popen] = {}
        self._watchers: dict[str, threading.Thread] = {}
        for directory in (self.experiments_dir, self.jobs_dir, self.exports_dir):
            directory.mkdir(parents=True, exist_ok=True)

    # ---- plugins and health -------------------------------------------------
    def plugins(self):
        return discover_plugins(self.plugin_path)

    def plugin(self, plugin_id: str):
        reg = self.plugins()
        try:
            return reg.get(plugin_id), reg
        except KeyError as exc:
            raise WorkbenchError(str(exc), 404, "unknown_plugin") from exc

    def doctor(self) -> dict[str, Any]:
        reg = self.plugins()
        native = {"available": False}
        try:
            from .native import require_native_backend, PINNED_SDK_COMMIT
            _, info = require_native_backend()
            native = {"available": True, "pinned_commit": PINNED_SDK_COMMIT, **info}
        except Exception as exc:
            native = {"available": False, "error": f"{type(exc).__name__}: {exc}",
                      "pinned_commit": "9e12b149b76a5c1ee57c694e3d5571194f2c56a6"}
        return {
            "home": str(self.home),
            "python": sys.version.split()[0],
            "environment": package_versions(),
            "native": native,
            "plugins": reg.list(),
            "plugin_errors": list(reg.errors),
            "pythonpath": os.environ.get("PYTHONPATH", ""),
            "legacy_registry_entries": len(legacy_registry.load()["experiments"]),
            "not_human_validation": True,
        }

    # ---- experiments --------------------------------------------------------
    def _exp_dir(self, experiment_id: str) -> Path:
        return _safe_child(self.experiments_dir, experiment_id)

    def _load_experiment(self, experiment_id: str) -> dict[str, Any]:
        exp_dir = self._exp_dir(experiment_id)
        draft_path = exp_dir / "draft.json"
        if not draft_path.exists():
            raise WorkbenchError(f"experiment not found: {experiment_id}", 404, "experiment_not_found")
        data = read_json(draft_path)
        frozen = (exp_dir / "protocol.json").exists()
        data["frozen"] = frozen
        if frozen:
            data["protocol_sha256"] = sha256_file(exp_dir / "protocol.json")
            data["protocol_file"] = str(exp_dir / "protocol.json")
        return data

    def create_experiment(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise WorkbenchError("request body must be an object")
        plugin_id = payload.get("plugin_id")
        if not isinstance(plugin_id, str) or not plugin_id:
            raise WorkbenchError("plugin_id is required")
        plugin, _ = self.plugin(plugin_id)
        study_id = payload.get("study_id") or f"STUDY-{secrets.token_hex(3).upper()}"
        title = payload.get("title") or getattr(plugin, "title", study_id)
        description = payload.get("description") or ""
        options = payload.get("options") or {}
        if not isinstance(options, dict):
            raise WorkbenchError("options must be an object")
        experiment_id = payload.get("experiment_id") or f"exp-{secrets.token_hex(4)}"
        with self._lock:
            exp_dir = self._exp_dir(experiment_id)
            if exp_dir.exists():
                raise WorkbenchError(f"experiment already exists: {experiment_id}", 409, "experiment_exists")
            try:
                protocol = plugin.default_protocol(study_id, title, description, options)
                manifest = validate_plugin_manifest(plugin)
            except (ValueError, PluginContractError) as exc:
                raise WorkbenchError(str(exc), 400, "invalid_protocol") from exc
            exp_dir.mkdir(parents=True)
            record = {
                "format": EXPERIMENT_FORMAT,
                "id": experiment_id,
                "plugin_id": plugin_id,
                "study_id": study_id,
                "title": title,
                "description": description,
                "options": options,
                "created_at": utc_now(),
                "plugin": manifest,
                "draft": protocol,
            }
            atomic_write_json(exp_dir / "draft.json", record)
            return self._load_experiment(experiment_id)

    def list_experiments(self) -> list[dict[str, Any]]:
        rows = []
        if self.experiments_dir.exists():
            for path in sorted(self.experiments_dir.iterdir(), reverse=True):
                if path.is_dir() and (path / "draft.json").exists():
                    try:
                        rows.append(self._load_experiment(path.name))
                    except Exception as exc:
                        rows.append({"id": path.name, "error": f"{type(exc).__name__}: {exc}", "frozen": False})
        return rows

    def get_experiment(self, experiment_id: str) -> dict[str, Any]:
        data = self._load_experiment(experiment_id)
        exp_dir = self._exp_dir(experiment_id)
        if data["frozen"]:
            data["protocol"] = read_json(exp_dir / "protocol.json")
            data["protocol_sha256_file"] = (exp_dir / "protocol.sha256").read_text(encoding="utf-8").strip() if (exp_dir / "protocol.sha256").exists() else None
        return data

    def update_draft(self, experiment_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise WorkbenchError("request body must be an object")
        with self._lock:
            data = self._load_experiment(experiment_id)
            if data["frozen"]:
                raise WorkbenchError("experiment is frozen; draft edits are refused", 409, "already_frozen")
            exp_dir = self._exp_dir(experiment_id)
            plugin, _ = self.plugin(data["plugin_id"])
            options = payload.get("options", data["options"])
            title = payload.get("title", data["title"])
            description = payload.get("description", data["description"])
            study_id = payload.get("study_id", data["study_id"])
            if not isinstance(options, dict):
                raise WorkbenchError("options must be an object")
            try:
                draft = plugin.default_protocol(study_id, title, description, options)
            except (ValueError, PluginContractError) as exc:
                raise WorkbenchError(str(exc), 400, "invalid_protocol") from exc
            record = dict(data)
            record.pop("frozen", None)
            record.pop("protocol_sha256", None)
            record.pop("protocol_file", None)
            record.update({
                "study_id": study_id, "title": title, "description": description,
                "options": options, "draft": draft, "updated_at": utc_now(),
            })
            atomic_write_json(exp_dir / "draft.json", record)
            return self._load_experiment(experiment_id)

    def freeze_experiment(self, experiment_id: str) -> dict[str, Any]:
        with self._lock:
            data = self._load_experiment(experiment_id)
            exp_dir = self._exp_dir(experiment_id)
            if (exp_dir / "protocol.json").exists():
                raise WorkbenchError("experiment protocol is already frozen", 409, "already_frozen")
            plugin, _ = self.plugin(data["plugin_id"])
            try:
                frozen = plugin.freeze_protocol(data["draft"], frozen_at=utc_now())
            except (ValueError, PluginContractError) as exc:
                raise WorkbenchError(str(exc), 400, "freeze_failed") from exc
            text = json.dumps(frozen, indent=2, sort_keys=True, allow_nan=False) + "\n"
            atomic_write_text(exp_dir / "protocol.json", text)
            digest = sha256_file(exp_dir / "protocol.json")
            atomic_write_text(exp_dir / "protocol.sha256", f"{digest}  protocol.json\n")
            record = dict(data)
            record.pop("frozen", None)
            record.pop("protocol_sha256", None)
            record.pop("protocol_file", None)
            record["frozen_at"] = frozen.get("frozen_at") or utc_now()
            record["frozen_protocol_sha256"] = digest
            record["draft"] = frozen
            atomic_write_json(exp_dir / "draft.json", record)
            return self._load_experiment(experiment_id)

    # ---- jobs ---------------------------------------------------------------
    def _job_dir(self, job_id: str) -> Path:
        return _safe_child(self.jobs_dir, job_id)

    def _load_job(self, job_dir: Path) -> dict[str, Any]:
        path = job_dir / "job.json"
        if not path.exists():
            raise WorkbenchError(f"job not found: {job_dir.name}", 404, "job_not_found")
        data = read_json(path)
        # Refresh process liveness for a running job if this manager has no watcher.
        if data.get("status") in ACTIVE_STATUSES and job_dir.name not in self._watchers:
            if not _pid_alive(data.get("pid")):
                self._mark_recovered(job_dir, data)
        return data

    def _write_job(self, job_dir: Path, data: dict[str, Any]) -> None:
        atomic_write_json(job_dir / "job.json", data)

    def _mark_recovered(self, job_dir: Path, data: dict[str, Any]) -> None:
        data = dict(data)
        data["status"] = "interrupted"
        data["finished_at"] = data.get("finished_at") or utc_now()
        data["error"] = data.get("error") or "worker process is no longer running; recovered as interrupted, not completed"
        data["recovered"] = True
        self._write_job(job_dir, data)
        manifest_path = job_dir / "manifest.json"
        if not manifest_path.exists():
            manifest = self._base_manifest(job_dir, data, "interrupted", {"status": "interrupted", "reason": data["error"]})
            atomic_write_json(manifest_path, manifest)
        else:
            manifest = read_json(manifest_path)
            if manifest.get("status") != "interrupted":
                manifest["status"] = "interrupted"
                manifest["outcome"] = {"status": "interrupted", "reason": data["error"]}
                atomic_write_json(manifest_path, manifest)

    def recover_jobs(self) -> list[dict[str, Any]]:
        """Recover queued/running jobs whose worker vanished (e.g. restart)."""
        recovered = []
        with self._lock:
            if not self.jobs_dir.exists():
                return recovered
            for job_dir in sorted(self.jobs_dir.iterdir()):
                if not job_dir.is_dir() or not (job_dir / "job.json").exists():
                    continue
                job = read_json(job_dir / "job.json")
                if job.get("status") in ACTIVE_STATUSES and job_dir.name not in self._procs and not _pid_alive(job.get("pid")):
                    self._mark_recovered(job_dir, job)
                    recovered.append({"job_id": job_dir.name, "status": "interrupted"})
        return recovered

    def create_job(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise WorkbenchError("request body must be an object")
        experiment_id = payload.get("experiment_id")
        split = payload.get("split") or "development"
        if split not in ("development", "confirmation"):
            raise WorkbenchError("split must be development or confirmation")
        if not isinstance(experiment_id, str) or not experiment_id:
            raise WorkbenchError("experiment_id is required")
        reproduce_of = payload.get("reproduce_of")
        with self._lock:
            exp = self._load_experiment(experiment_id)
            exp_dir = self._exp_dir(experiment_id)
            protocol_path = exp_dir / "protocol.json"
            if not protocol_path.exists():
                raise WorkbenchError(
                    "protocol must be frozen before execution; freeze the experiment first" if split == "confirmation"
                    else "protocol must be frozen before execution",
                    409, "protocol_not_frozen",
                )
            protocol = read_json(protocol_path)
            plugin, _ = self.plugin(exp["plugin_id"])
            # Verify the stored protocol hash and frozen shape before launching.
            expected = (exp_dir / "protocol.sha256").read_text(encoding="utf-8").split()[0]
            actual = sha256_file(protocol_path)
            if actual != expected:
                raise WorkbenchError("frozen protocol digest mismatch", 409, "protocol_tampered")
            try:
                valid = plugin.validate_protocol(protocol, require_frozen=True)
                if valid.get("code_sha256") != plugin.code_hashes():
                    raise ValueError("scientific code changed after protocol freeze")
            except (ValueError, PluginContractError) as exc:
                raise WorkbenchError(str(exc), 409, "protocol_invalid") from exc
            if reproduce_of is not None:
                original_dir = self._job_dir(str(reproduce_of))
                original = self._load_job(original_dir)
                if original.get("experiment_id") != experiment_id or original.get("split") != split:
                    raise WorkbenchError("reproduction must use the same experiment and split")
                if original.get("status") not in ("completed", "disagreement") or not (original_dir / "results.json").exists():
                    raise WorkbenchError("only a completed job with results can be reproduced", 409, "not_reproducible")
            job_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"
            job_dir = _safe_child(self.jobs_dir, job_id)
            while job_dir.exists():
                job_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"
                job_dir = _safe_child(self.jobs_dir, job_id)
            job_dir.mkdir(parents=True)
            job = {
                "format": JOB_FORMAT,
                "id": job_id,
                "experiment_id": experiment_id,
                "plugin_id": exp["plugin_id"],
                "study_id": exp["study_id"],
                "title": exp["title"],
                "split": split,
                "kind": "reproduce" if reproduce_of else "run",
                "reproduce_of": reproduce_of,
                "status": "queued",
                "created_at": utc_now(),
                "started_at": None,
                "finished_at": None,
                "pid": None,
                "protocol_sha256": actual,
                "protocol_file": str(protocol_path),
                "result_sha256": None,
                "reproduction": None,
                "error": None,
                "options": exp.get("options", {}),
                "not_human_validation": True,
            }
            if reproduce_of is not None:
                job["reproduce_of_dir"] = str(self._job_dir(str(reproduce_of)))
            self._write_job(job_dir, job)
            self._start_worker(job_dir, job)
            return self.inspect_job(job_id)

    def _start_worker(self, job_dir: Path, job: dict[str, Any]) -> None:
        log_path = job_dir / "worker.log"
        if not log_path.exists():
            log_path.write_text("", encoding="utf-8")
        (job_dir / "logs.jsonl").touch(exist_ok=True)
        job["status"] = "queued"
        job["queued_at"] = utc_now()
        self._write_job(job_dir, job)
        try:
            log_fh = open(log_path, "a", encoding="utf-8")
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-m", "workbench.worker", str(job_dir)],
                    cwd=str(REPO), env=_worker_env(self.plugin_path), text=True,
                    stdout=log_fh,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
            finally:
                log_fh.close()
        except Exception as exc:
            job["status"] = "failed"
            job["finished_at"] = utc_now()
            job["error"] = f"failed to launch worker: {type(exc).__name__}: {exc}"
            self._write_job(job_dir, job)
            return
        job["status"] = "running"
        job["pid"] = proc.pid
        job["started_at"] = utc_now()
        self._write_job(job_dir, job)
        self._procs[job_dir.name] = proc
        watcher = threading.Thread(target=self._watch, args=(job_dir.name, proc), daemon=True)
        self._watchers[job_dir.name] = watcher
        watcher.start()

    def _watch(self, job_id: str, proc: subprocess.Popen) -> None:
        try:
            rc = proc.wait()
            job_dir = self._job_dir(job_id)
            try:
                with self._lock:
                    job = read_json(job_dir / "job.json")
                    if job.get("status") in ACTIVE_STATUSES:
                        manifest_path = job_dir / "manifest.json"
                        if manifest_path.exists():
                            manifest = read_json(manifest_path)
                            status = manifest.get("status") or ("failed" if rc else "completed")
                            job["error"] = (manifest.get("outcome") or {}).get("error") or job.get("error")
                        else:
                            status = "failed"
                            job["error"] = f"worker exited with code {rc} without writing a manifest"
                        job["status"] = status
                        job["exit_code"] = rc
                        job["finished_at"] = utc_now()
                        self._write_job(job_dir, job)
                    else:
                        job["exit_code"] = rc
                        self._write_job(job_dir, job)
            except OSError:
                return
        finally:
            with self._lock:
                self._procs.pop(job_id, None)
                self._watchers.pop(job_id, None)

    def shutdown(self, timeout: float = 10.0) -> None:
        """Wait for worker watcher threads to finish writing receipts.

        Workers write their own terminal job.json before exiting, while the
        watcher updates exit_code after proc.wait().  Callers that remove a
        temporary data home must join watchers first so no write races rmtree.
        """
        with self._lock:
            watchers = list(self._watchers.values())
        deadline = time.time() + timeout
        for watcher in watchers:
            remaining = max(0.0, deadline - time.time())
            watcher.join(remaining)

    def inspect_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            job_dir = self._job_dir(job_id)
            job = self._load_job(job_dir)
            out = dict(job)
            out["job_dir"] = str(job_dir)
            for name in ("manifest.json", "reproduction.json"):
                if (job_dir / name).exists():
                    out[name.split(".")[0]] = read_json(job_dir / name)
            if (job_dir / "results.json").exists():
                try:
                    out["result_summary"] = self._result_summary(read_json(job_dir / "results.json"))
                except Exception as exc:
                    out["result_error"] = f"{type(exc).__name__}: {exc}"
            logs = job_dir / "logs.jsonl"
            out["log_events"] = _tail_logs(logs, 200)
            out["has_report"] = (job_dir / "report.md").exists()
            out["has_results"] = (job_dir / "results.json").exists()
            return out

    def _result_summary(self, result: dict[str, Any]) -> dict[str, Any]:
        summary: dict[str, Any] = {
            "split": result.get("split"),
            "result_status": result.get("result_status"),
            "n_paired_seeds": result.get("n_paired_seeds"),
            "outcomes": result.get("outcomes"),
            "evidence_class": result.get("evidence_class"),
            "not_human_validation": "not_human_validation" in result,
            "scientific_result_sha256": scientific_result_sha256(result),
            "paired_contrasts": result.get("paired_contrasts"),
            "cost": result.get("cost"),
            "misspecified_models": result.get("misspecified_models"),
            "naive_item_pseudoreplication": result.get("naive_item_pseudoreplication"),
            "model_version": result.get("model_version"),
            "model_fingerprint": result.get("model_fingerprint"),
        }
        if "gates" in result:
            summary["gates"] = result["gates"]
        return summary

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = []
            if self.jobs_dir.exists():
                for job_dir in sorted(self.jobs_dir.iterdir(), reverse=True):
                    if not job_dir.is_dir() or not (job_dir / "job.json").exists():
                        continue
                    try:
                        job = self._load_job(job_dir)
                        rows.append({
                            "id": job["id"], "experiment_id": job.get("experiment_id"),
                            "plugin_id": job.get("plugin_id"), "title": job.get("title"),
                            "study_id": job.get("study_id"), "split": job.get("split"),
                            "kind": job.get("kind"), "status": job.get("status"),
                            "created_at": job.get("created_at"), "started_at": job.get("started_at"),
                            "finished_at": job.get("finished_at"), "error": job.get("error"),
                            "reproduce_of": job.get("reproduce_of"),
                            "reproduction_match": (job.get("reproduction") or {}).get("match"),
                            "recovered": job.get("recovered", False),
                        })
                    except Exception as exc:
                        rows.append({"id": job_dir.name, "status": "error", "error": f"{type(exc).__name__}: {exc}"})
            return rows

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            job_dir = self._job_dir(job_id)
            job = self._load_job(job_dir)
            pid = job.get("pid")
            if job.get("status") not in ACTIVE_STATUSES or not _pid_alive(pid):
                raise WorkbenchError("job is not running", 409, "not_running")
            try:
                os.kill(pid, signal.SIGINT)
            except ProcessLookupError:
                pass
            proc = self._procs.get(job_id)
            deadline = time.time() + 8
            while time.time() < deadline and _pid_alive(pid):
                if proc is not None and proc.poll() is not None:
                    break
                time.sleep(0.05)
            if _pid_alive(pid):
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                time.sleep(0.5)
            if _pid_alive(pid):
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            # If the worker couldn't handle SIGINT (or was killed), record it.
            job = read_json(job_dir / "job.json")
            if job.get("status") in ACTIVE_STATUSES:
                self._mark_recovered(job_dir, {**job, "error": "cancelled by user; worker did not finish cleanly"})
                job = read_json(job_dir / "job.json")
                job["status"] = "interrupted"
                job["cancelled"] = True
                self._write_job(job_dir, job)
            return self.inspect_job(job_id)

    def job_logs(self, job_id: str, offset: int = 0) -> dict[str, Any]:
        job_dir = self._job_dir(job_id)
        if not (job_dir / "job.json").exists():
            raise WorkbenchError(f"job not found: {job_id}", 404, "job_not_found")
        path = job_dir / "logs.jsonl"
        events: list[dict[str, Any]] = []
        raw = ""
        if path.exists():
            raw = path.read_text(encoding="utf-8")
            for line in raw.splitlines()[offset:]:
                if line.strip():
                    try:
                        events.append(json.loads(line))
                    except Exception:
                        events.append({"stage": "log", "message": line})
        return {"events": events, "next_offset": len(raw.splitlines())}

    # ---- integrity, export, compare ----------------------------------------
    def _base_manifest(self, job_dir: Path, job: dict[str, Any], status: str,
                       outcome: dict[str, Any]) -> dict[str, Any]:
        outputs = {}
        for path in sorted(job_dir.rglob("*")):
            if path.is_file() and path.name not in ("manifest.json", "job.json"):
                outputs[str(path.relative_to(job_dir))] = sha256_file(path)
        protocol_path = job_dir.parent.parent / "experiments" / job["experiment_id"] / "protocol.json"
        protocol_file_sha = sha256_file(protocol_path) if protocol_path.exists() else None
        return {
            "format": JOB_FORMAT,
            "job_id": job["id"],
            "experiment_id": job["experiment_id"],
            "plugin_id": job["plugin_id"],
            "study_id": job["study_id"],
            "split": job["split"],
            "status": status,
            "kind": job.get("kind"),
            "reproduce_of": job.get("reproduce_of"),
            "protocol_sha256": job.get("protocol_sha256"),
            "protocol_file_sha256": protocol_file_sha,
            "outputs": outputs,
            "outcome": outcome,
            "finished_at": utc_now(),
        }

    def verify_job(self, job_id: str) -> dict[str, Any]:
        job_dir = self._job_dir(job_id)
        job = self._load_job(job_dir)
        manifest_path = job_dir / "manifest.json"
        if not manifest_path.exists():
            raise WorkbenchError("job has no manifest", 409, "not_verifiable")
        manifest = read_json(manifest_path)
        errors = []
        if manifest.get("format") != JOB_FORMAT:
            errors.append("manifest format mismatch")
        required = {"report.md"}
        if manifest.get("status") == "completed" or manifest.get("status") == "disagreement":
            required.add("results.json")
        for name in required:
            if name not in manifest.get("outputs", {}):
                errors.append(f"missing required artifact: {name}")
        for rel_name, wanted in manifest.get("outputs", {}).items():
            rel = Path(rel_name)
            if rel.is_absolute() or ".." in rel.parts:
                errors.append(f"unsafe artifact path: {rel_name}")
                continue
            path = job_dir / rel
            if not path.is_file() or path.is_symlink():
                errors.append(f"missing artifact: {rel_name}")
                continue
            try:
                actual = sha256_file(path)
            except OSError as exc:
                errors.append(f"unreadable artifact {rel_name}: {exc}")
                continue
            if actual != wanted:
                errors.append(f"artifact mismatch: {rel_name}")
        protocol_file = job_dir.parent.parent / "experiments" / job["experiment_id"] / "protocol.json"
        if protocol_file.exists():
            actual = sha256_file(protocol_file)
            if manifest.get("protocol_file_sha256") != actual:
                errors.append("frozen protocol file hash differs from manifest")
            if manifest.get("protocol_sha256") != actual:
                errors.append("manifest protocol digest differs from frozen protocol file")
            sha_path = protocol_file.with_name("protocol.sha256")
            if sha_path.exists() and sha_path.read_text(encoding="utf-8").split()[0] != actual:
                errors.append("protocol.sha256 receipt mismatch")
        else:
            errors.append("experiment frozen protocol file is missing")
        if manifest.get("protocol_sha256") != job.get("protocol_sha256"):
            errors.append("job protocol digest differs from manifest")
        return {"verified": not errors, "errors": errors, "job_id": job_id,
                "status": manifest.get("status"), "manifest_file_sha256": sha256_file(manifest_path)}

    def export_job(self, job_id: str, out: Path | str | None = None) -> dict[str, Any]:
        inspection = self.verify_job(job_id)
        if not inspection["verified"]:
            raise WorkbenchError("cannot export unverified job: " + "; ".join(inspection["errors"]), 409, "verification_failed")
        job_dir = self._job_dir(job_id)
        job = self._load_job(job_dir)
        if job.get("status") not in ("completed", "disagreement", "failed", "interrupted", "cancelled"):
            raise WorkbenchError("job has not finished; wait before exporting", 409, "not_finished")
        out_dir = Path(out).expanduser().resolve() if out else self.exports_dir / job_id
        if out_dir.exists():
            raise WorkbenchError(f"refusing to overwrite existing export: {out_dir}", 409, "export_exists")
        out_dir.mkdir(parents=True)
        files = ["protocol.json", "protocol.sha256", "results.json", "report.md", "manifest.json", "reproduction.json"]
        copied = []
        exp_dir = self.experiments_dir / job["experiment_id"]
        for src in [exp_dir / name for name in ("protocol.json", "protocol.sha256")] + [job_dir / name for name in files[2:]]:
            if src.exists():
                shutil.copy2(src, out_dir / src.name)
                copied.append(src.name)
        # Stable protocol copy is included as the frozen artifact.
        readme = (
            f"# IEL Research Workbench reproduction package: {job_id}\n\n"
            f"- Experiment: `{job['experiment_id']}` (`{job['plugin_id']}`)\n"
            f"- Study: `{job['study_id']}`\n- Split: `{job['split']}`\n- Status: `{job['status']}`\n"
            f"- Protocol SHA-256: `{job['protocol_sha256']}`\n"
            f"- Evidence class: **{read_json(exp_dir / 'protocol.json').get('evidence_class')}**\n"
            "- This is a synthetic platform demonstration, not human validation.\n\n"
            "## Artifacts\n\n" + "\n".join(f"- `{name}`" for name in sorted(copied + ['README.md'])) +
            "\n\n## Verify\n\n```sh\npython -m workbench verify --run <this-directory> --sha256 <manifest.sha256>\n```\n\n"
            "The manifest hashes every artifact in this directory except itself and README.md; "
            "the frozen protocol digest is checked against protocol.sha256. The `results.json` contains "
            "the paired uncertainty intervals, costs, misspecification diagnostics and (for confirmation) "
            "prespecified gate outcomes without re-tuning.\n"
        )
        atomic_write_text(out_dir / "README.md", readme)
        tree = tree_digest(out_dir)
        return {"export_dir": str(out_dir), "files": sorted(p.name for p in out_dir.iterdir()), "tree": tree}

    def compare_jobs(self, a_id: str, b_id: str) -> dict[str, Any]:
        a_dir, b_dir = self._job_dir(a_id), self._job_dir(b_id)
        for d in (a_dir, b_dir):
            if not (d / "results.json").exists():
                raise WorkbenchError(f"results.json missing for job {d.name}", 409, "missing_results")
        a, b = read_json(a_dir / "results.json"), read_json(b_dir / "results.json")
        diff = scientific_diff_keys(a, b)
        return {
            "a": a_id, "b": b_id,
            "scientific_equal": not diff,
            "differing_sections": diff,
            "a_scientific_sha256": scientific_result_sha256(a),
            "b_scientific_sha256": scientific_result_sha256(b),
        }

    def reproduce_job(self, job_id: str) -> dict[str, Any]:
        source = self._load_job(self._job_dir(job_id))
        return self.create_job({
            "experiment_id": source["experiment_id"], "split": source["split"],
            "reproduce_of": job_id,
        })

    def job_file(self, job_id: str, rel_name: str) -> Path:
        job_dir = self._job_dir(job_id).resolve()
        target = (job_dir / rel_name).resolve()
        if job_dir not in target.parents or not target.is_file() or target.is_symlink():
            raise WorkbenchError("file not found", 404, "file_not_found")
        return target


def _tail_logs(path: Path, limit: int) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    for line in lines[-limit:]:
        try:
            out.append(json.loads(line))
        except Exception:
            if line.strip():
                out.append({"stage": "log", "message": line})
    return out


__all__ = ["LabManager", "WorkbenchError", "default_home", "utc_now", "JOB_FORMAT", "EXPERIMENT_FORMAT"]
