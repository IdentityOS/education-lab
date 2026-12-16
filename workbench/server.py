"""A small local research interface. No fabricated results: every run invokes the CLI."""
from __future__ import annotations

import json
import mimetypes
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from . import registry
from .runner import REPO, RUNS
from .util import read_json

INDEX = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>IEL Research Workbench</title>
<style>
body{font-family:system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#17202a}
h1{margin-bottom:0}.muted{color:#5d6d7e}.grid{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.card{border:1px solid #d5dbdb;border-radius:8px;padding:1rem;margin:1rem 0}
table{width:100%;border-collapse:collapse}td,th{padding:.35rem;border-bottom:1px solid #eee;text-align:left;font-size:.9rem}
button{padding:.45rem .8rem;border:1px solid #2471a3;background:#2471a3;color:white;border-radius:5px;cursor:pointer}
input,select{padding:.35rem;margin:.2rem 0;width:100%;box-sizing:border-box}
pre{background:#f4f6f7;padding:1rem;overflow:auto;max-height:28rem}.warn{background:#fef9e7;border-left:4px solid #f1c40f;padding:.7rem}
</style></head><body>
<h1>IEL Research Workbench</h1><p class="muted">Executable research experiments, comparisons and reproducibility packages. Every result below comes from a real command.</p>
<div class="warn"><b>Scope:</b> synthetic experiments are not children. E-TRIALS results are retrospective human-data benchmarking (class A), not prospective validation. No restricted raw data is served.</div>
<div class="grid"><div class="card"><h2>Run an experiment</h2>
<label>Experiment<select id="exp"></select></label>
<label>E-TRIALS data directory (optional, human benchmark only)<input id="data" placeholder="/path/to/etrials"></label>
<button onclick="runExp()">Freeze &amp; execute</button><p id="status" class="muted"></p></div>
<div class="card"><h2>Why this exists</h2><p>Select a registered experiment, freeze a machine-readable config, execute the real research code, inspect gates and limitations, then export a package. The CLI is the source of truth.</p>
<pre>python -m workbench registry
python -m workbench reproduce --experiment IEL-010
python -m workbench human --data-dir /path/to/etrials
python -m workbench serve</pre></div></div>
<div class="card"><h2>Recent runs</h2><table id="runs"><thead><tr><th>Run</th><th>Experiment</th><th>Status</th><th>Report</th></tr></thead><tbody></tbody></table></div>
<div class="card"><h2>Output</h2><pre id="out">Select an experiment and run it.</pre></div>
<script>
async function load(){
 const r=await fetch('/api/registry'); const j=await r.json(); const s=document.getElementById('exp');
 for(const e of j.experiments){const o=document.createElement('option');o.value=e.id;o.textContent=e.id+' — '+e.title+' ['+e.reproducibility.tier+']';s.appendChild(o);}
 const rr=await fetch('/api/runs'); const runs=await rr.json(); const tb=document.querySelector('#runs tbody'); tb.innerHTML='';
 for(const x of runs){const tr=document.createElement('tr');tr.innerHTML='<td>'+x.run_id+'</td><td>'+x.experiment_id+'</td><td>'+x.status+'</td><td><a href="/runs/'+x.run_id+'/report.md">report</a></td>';tb.appendChild(tr);}
}
async function runExp(){
 const status=document.getElementById('status'); status.textContent='Running…';
 const body={experiment_id:document.getElementById('exp').value,data_dir:document.getElementById('data').value||null};
 const r=await fetch('/api/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
 const j=await r.json(); document.getElementById('out').textContent=JSON.stringify(j,null,2); status.textContent='Done.'; load();
}
load();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body: bytes, content_type="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, INDEX.encode("utf-8"), "text/html; charset=utf-8")
            return
        if self.path == "/api/registry":
            self._send(200, json.dumps(registry.load()).encode("utf-8"))
            return
        if self.path == "/api/runs":
            rows = []
            if RUNS.exists():
                for d in sorted(RUNS.iterdir(), reverse=True):
                    m = d / "manifest.json"
                    if m.exists():
                        data = read_json(m)
                        rows.append({"run_id": d.name, "experiment_id": data.get("experiment_id"), "status": data.get("status")})
            self._send(200, json.dumps(rows).encode("utf-8"))
            return
        if self.path.startswith("/runs/"):
            rel = unquote(self.path[len("/runs/"):])
            target = (RUNS / rel).resolve()
            if RUNS.resolve() not in target.parents or not target.exists() or not target.is_file():
                self._send(404, b"not found", "text/plain")
                return
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            self._send(200, target.read_bytes(), ctype)
            return
        self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/run":
            self._send(404, b"not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            self._send(400, b'{"error":"invalid json"}')
            return
        experiment = body.get("experiment_id")
        if not experiment:
            self._send(400, b'{"error":"experiment_id required"}')
            return
        cmd = [sys.executable, "-m", "workbench", "run", "--experiment", experiment]
        data_dir = body.get("data_dir")
        if data_dir:
            cmd.extend(["--data-dir", data_dir])
        proc = subprocess.run(cmd, cwd=str(REPO), text=True, capture_output=True, timeout=1200)
        payload = {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
        self._send(200 if proc.returncode == 0 else 500, json.dumps(payload).encode("utf-8"))


def serve(host="127.0.0.1", port=8765):
    print(f"IEL Research Workbench: http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
