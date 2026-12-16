"""Subprocess worker that executes one frozen experiment job.

Run as ``python -m workbench.worker <job-directory>``.  The worker writes only
real artifacts: logs, results, report and a hashed manifest.  On SIGINT it
records ``interrupted`` and exits 130 rather than claiming completion.
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any

from .extensions import discover_plugins
from .lab import JOB_FORMAT, utc_now
from .runs import atomic_write_json, atomic_write_text, scientific_diff_keys, scientific_result_copy, scientific_result_sha256
from .util import package_versions, read_json, sha256_file


def _append_log(path: Path, event: dict[str, Any]) -> None:
    event = {"timestamp": utc_now(), **event}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, sort_keys=True, allow_nan=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _finalize_manifest(job_dir: Path, job: dict[str, Any], status: str,
                       outcome: dict[str, Any]) -> dict[str, Any]:
    # Hash every artifact except manifest.json itself.  The job-local log and
    # job.json are part of the evidence package too.
    outputs = {}
    for path in sorted(job_dir.rglob("*")):
        if path.is_file() and path.name not in ("manifest.json", "job.json"):
            outputs[str(path.relative_to(job_dir))] = sha256_file(path)
    exp_dir = Path(job.get("protocol_file", "")).resolve().parent if job.get("protocol_file") else None
    protocol_file = exp_dir / "protocol.json" if exp_dir else None
    manifest = {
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
        "protocol_file_sha256": sha256_file(protocol_file) if protocol_file and protocol_file.exists() else None,
        "code_hashes": read_json(protocol_file).get("code_sha256") if protocol_file and protocol_file.exists() else None,
        "environment": package_versions(),
        "outputs": outputs,
        "outcome": outcome,
        "finished_at": utc_now(),
        "not_human_validation": True,
    }
    atomic_write_json(job_dir / "manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("usage: python -m workbench.worker <job-dir>", file=sys.stderr)
        return 2
    job_dir = Path(args[0]).resolve()
    job_path = job_dir / "job.json"
    job = read_json(job_path)
    logs_path = job_dir / "logs.jsonl"
    logs_path.touch(exist_ok=True)
    started = utc_now()

    def progress(event: dict[str, Any]) -> None:
        safe = {k: v for k, v in event.items() if k in ("stage", "completed", "total", "message")}
        _append_log(logs_path, safe)

    try:
        _append_log(logs_path, {"stage": "start", "message": f"worker started for {job['study_id']} / {job['split']}"})
        plugin_registry = discover_plugins()
        plugin = plugin_registry.get(job["plugin_id"])
        protocol_path = Path(job["protocol_file"])
        expected_digest = job["protocol_sha256"]
        if sha256_file(protocol_path) != expected_digest:
            raise ValueError("frozen protocol file changed after job creation")
        protocol = read_json(protocol_path)
        plugin.validate_protocol(protocol, require_frozen=True)
        if protocol.get("code_sha256") != plugin.code_hashes():
            raise ValueError("scientific code changed after protocol freeze")
        store_root = job_dir / "population"
        result = plugin.run_split(
            protocol, job["split"], store_root=store_root,
            protocol_path=protocol_path, progress=progress,
        )
        result = dict(result)
        result["job_id"] = job["id"]
        result["split"] = job["split"]
        result["result_status"] = result.get("result_status") or (
            "confirmation" if job["split"] == "confirmation" else "development_exploratory_not_confirmation"
        )
        result["not_human_validation"] = True
        result["generated_at"] = utc_now()
        result["evidence_class"] = protocol.get("evidence_class")
        atomic_write_json(job_dir / "results.json", result)
        _append_log(logs_path, {"stage": "write", "completed": 1, "total": 1, "message": "results.json written"})

        status = "completed"
        outcome: dict[str, Any] = {
            "status": "completed",
            "split": job["split"],
            "result_status": result.get("result_status"),
            "scientific_result_sha256": scientific_result_sha256(result),
        }
        if "gates" in result:
            outcome["all_gates_passed"] = result["gates"].get("all_passed")
            outcome["gates"] = {k: bool(v.get("passed")) for k, v in result["gates"].get("checks", {}).items()}
        if job.get("reproduce_of"):
            original_dir = Path(job.get("reproduce_of_dir", ""))
            original = read_json(original_dir / "results.json")
            diff = scientific_diff_keys(original, result)
            reproduction = {
                "original_job": job["reproduce_of"],
                "match": not diff,
                "differing_sections": diff,
                "original_scientific_sha256": scientific_result_sha256(original),
                "rerun_scientific_sha256": scientific_result_sha256(result),
                "excluded_metadata": ["environment", "elapsed", "population.store", "job_id", "generated_at"],
                "note": "Same-machine rerun comparison; execution evidence, not external independent reproduction.",
            }
            atomic_write_json(job_dir / "reproduction.json", reproduction)
            outcome["reproduction"] = reproduction
            if diff:
                status = "disagreement"
                outcome["status"] = "disagreement"
                outcome["reason"] = "scientific results differed from original job"
            else:
                _append_log(logs_path, {"stage": "reproduce", "completed": 1, "total": 1,
                                        "message": "scientific results match original job"})
        report_meta = {
            "run_kind": job.get("kind") or "run",
            "job_id": job["id"],
            "protocol_sha256": result.get("protocol_sha256"),
            "protocol_file_sha256": result.get("protocol_file_sha256"),
            "code_hashes": result.get("code_sha256"),
        }
        try:
            report = plugin.build_report(result, protocol, report_meta)
        except Exception as exc:
            report = (
                f"# {protocol.get('title')}\n\nReport generation error: {type(exc).__name__}: {exc}\n\n"
                f"- Job: `{job['id']}`\n- Status: `{status}`\n- Evidence class: {protocol.get('evidence_class')}\n"
            )
        atomic_write_text(job_dir / "report.md", report)
        _append_log(logs_path, {"stage": "complete", "completed": 1, "total": 1,
                                "message": f"job finished with status {status}"})
        manifest = _finalize_manifest(job_dir, job, status, outcome)
        job["status"] = status
        job["finished_at"] = utc_now()
        job["result_sha256"] = outcome["scientific_result_sha256"]
        job["reproduction"] = outcome.get("reproduction")
        job["error"] = outcome.get("reason")
        atomic_write_json(job_path, job)
        return 0 if status == "completed" else 1
    except KeyboardInterrupt:
        _append_log(logs_path, {"stage": "interrupted", "message": "interrupted by SIGINT; partial artifacts are not a completed run"})
        outcome = {"status": "interrupted", "reason": "interrupted by SIGINT; partial artifacts are not a completed run"}
        job["status"] = "interrupted"
        job["finished_at"] = utc_now()
        job["error"] = outcome["reason"]
        try:
            # Best-effort report so the interrupted job can still be inspected.
            if not (job_dir / "report.md").exists():
                atomic_write_text(job_dir / "report.md",
                                  f"# Interrupted job {job['id']}\n\nThis run was interrupted and is not a completed run.\n")
        except Exception:
            pass
        _finalize_manifest(job_dir, job, "interrupted", outcome)
        atomic_write_json(job_path, job)
        return 130
    except Exception as exc:
        tb = traceback.format_exc()
        _append_log(logs_path, {"stage": "error", "message": f"{type(exc).__name__}: {exc}"})
        outcome = {"status": "failed", "error": f"{type(exc).__name__}: {exc}", "traceback": tb[-4000:]}
        job["status"] = "failed"
        job["finished_at"] = utc_now()
        job["error"] = outcome["error"]
        try:
            if not (job_dir / "report.md").exists():
                atomic_write_text(job_dir / "report.md",
                                  f"# Failed job {job['id']}\n\n- Error: `{outcome['error']}`\n- Not a completed run.\n")
        except Exception:
            pass
        _finalize_manifest(job_dir, job, "failed", outcome)
        atomic_write_json(job_path, job)
        print(tb, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
