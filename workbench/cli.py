"""Command-line interface for the IEL Research Workbench."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import config as configlib
from . import registry
from .integrity import verify
from .runner import REPO, RUNS, run_experiment
from .util import canonical_json, package_versions, read_json, sha256_file, write_json


def cmd_registry(args):
    data = registry.load()
    if args.json:
        print(canonical_json(data), end="")
        return 0
    print(f"{'ID':16} {'Tier':12} {'Verified':9} Title")
    for exp in data["experiments"]:
        print(f"{exp['id']:16} {exp['reproducibility']['tier']:12} "
              f"{str(exp['reproducibility']['verified_reproducible']):9} {exp['title']}")
    return 0


def cmd_doctor(args):
    checks = []
    checks.append(("repository", (REPO / "workbench" / "registry.json").exists()))
    checks.append(("registry_valid", not registry.validate(registry.load())))
    checks.append(("python", sys.version_info >= (3, 10)))
    for name in ("numpy", "scipy"):
        try:
            __import__(name)
            checks.append((name, True))
        except Exception:
            checks.append((name, False))
    for name in ("pandas", "pyBKT"):
        try:
            __import__(name)
            checks.append((name, True))
        except Exception:
            checks.append((name, False))
    data = os.environ.get("ETRIALS_DATA_DIR")
    checks.append(("ETRIALS_DATA_DIR", bool(data and Path(data).exists())))
    for name, ok in checks:
        print(f"{'OK ' if ok else 'MISS'} {name}")
    return 0 if all(ok for name, ok in checks if name in ("repository", "registry_valid", "python")) else 1


def _print_run(result):
    print(f"run: {result['run_dir']}")
    print("manifest_sha256:", sha256_file(Path(result["run_dir"]) / "manifest.json"))
    print(f"status: {result['manifest']['status']}")
    print(f"config_sha256: {result['manifest']['config_sha256']}")
    print(f"report: {Path(result['run_dir']) / 'report.md'}")


def cmd_run(args):
    try:
        result = run_experiment(
            args.experiment,
            args.config,
            args.out,
            execute=not getattr(args, "no_execute", False),
            data_dir=getattr(args, "data_dir", None),
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        print("use a new --out directory; existing runs are never overwritten", file=sys.stderr)
        return 2
    _print_run(result)
    return 0 if result["manifest"]["status"] in ("completed", "frozen_only") else 2


def cmd_human(args):
    from .human.etrials import run_benchmark

    data_dir = args.data_dir or os.environ.get("ETRIALS_DATA_DIR")
    if not data_dir:
        print("set --data-dir or ETRIALS_DATA_DIR", file=sys.stderr)
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = Path(args.out) if args.out else RUNS / f"{stamp}-human-benchmark"
    if out.exists():
        print(f"refusing to overwrite existing output: {out}", file=sys.stderr)
        return 2
    results = run_benchmark(Path(data_dir), out)
    print(f"wrote {out / 'results.json'}")
    for name, m in results["methods"].items():
        print(f"{name:20} material_sign={m['sign_accuracy_material']:.3f} mae={m['mae_effect']:.3f} "
              f"coverage={m['interval_coverage_95']:.3f} abstain={m['abstention_rate']:.3f}")
    return 0


def cmd_verify(args):
    try:
        print("verified manifest:", verify(args.run, args.sha256))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        print("verification failed:", exc, file=sys.stderr)
        return 2
    return 0


def cmd_compare(args):
    runs = []
    for path in args.run:
        p = Path(path)
        if not (p / "results.json").exists():
            print(f"missing results.json in {p}", file=sys.stderr)
            return 2
        data = read_json(p / "results.json")
        runs.append((p.name, data))
    for name, data in runs:
        print(f"=== {name} ===")
        if "methods" in data and isinstance(data["methods"], dict):
            for method, m in data["methods"].items():
                if isinstance(m, dict) and "sign_accuracy_material" in m:
                    print(f"  {method:20} material_sign={m['sign_accuracy_material']:.3f} "
                          f"mae={m['mae_effect']:.3f} coverage={m['interval_coverage_95']:.3f}")
        elif "gates" in data:
            print(json.dumps(data["gates"], indent=2, sort_keys=True))
        else:
            print(json.dumps(data, indent=2, sort_keys=True)[:2000])
    return 0


def cmd_export(args):
    run_dir = Path(args.run)
    if not run_dir.exists():
        print(f"run not found: {run_dir}", file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else run_dir / "export"
    if out.exists():
        print("refusing to overwrite existing export", file=sys.stderr)
        return 2
    try:
        verify(run_dir)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        print("cannot export unverified run:", exc, file=sys.stderr)
        return 2
    out.mkdir(parents=True)
    for name in ("config.json", "config.frozen.json", "config.sha256", "manifest.json", "report.md", "results.json", "per_contrast.csv"):
        src = run_dir / name
        if name in read_json(run_dir / "manifest.json")["outputs"] or name == "manifest.json":
            shutil.copy2(src, out / name)
    exp_id = read_json(run_dir / "manifest.json")["experiment_id"]
    exp = registry.get(exp_id)
    write_json(out / "registry-entry.json", exp)
    (out / "README.md").write_text(
        "# IEL reproduction package\n\n"
        f"Experiment: `{exp_id}`\n\n"
        "This package contains the frozen configuration, manifest, result artifacts, report and "
        "registry entry. It does not contain restricted raw data. To reproduce, run from a clean "
        "checkout:\n\n"
        "```sh\n"
        f"python -m workbench reproduce --experiment {exp_id} --out /tmp/iel-repro\n"
        "```\n\n"
        "See `report.md` for the exact command and limitations. A completed rerun is execution "
        "evidence, not external independent reproduction.\n",
        encoding="utf-8",
    )
    print(f"exported {out}")
    return 0


def cmd_learners(args):
    from .learners import LEARNERS

    for name, cls in LEARNERS.items():
        obj = cls()
        meta = obj.metadata()
        status = "available"
        if meta.get("optional_dependencies"):
            try:
                for dep in meta["optional_dependencies"]:
                    __import__(dep)
            except Exception:
                status = "missing optional dependency"
        print(f"{name:12} {status:24} {meta['license']:10} {meta['source']}")
    return 0


def cmd_learner_demo(args):
    from .learners import get

    learner = get(args.learner)
    if args.learner == "pybkt":
        try:
            learner.initialize(seed=2026)
            result = learner.evaluate()
        except Exception as exc:
            print(f"pyBKT demo unavailable: {exc}", file=sys.stderr)
            return 2
        print(json.dumps({"learner": learner.metadata(), "evaluation": result}, indent=2, sort_keys=True))
        return 0
    learner.initialize(seed=2026)
    result = {"state": learner.state(), "prediction": learner.predict({"design_index": 0}).__dict__}
    print(json.dumps({"learner": learner.metadata(), **result}, indent=2, sort_keys=True))
    return 0


def cmd_acceptance(args):
    print("Running workbench tests...")
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=REPO)
    if proc.returncode != 0:
        return proc.returncode
    print("Running reference experiment (IEL-010 discovery + confirmation)...")
    result = run_experiment("IEL-010", out_dir=RUNS / "acceptance-IEL-010")
    _print_run(result)
    return 0 if result["manifest"]["status"] == "completed" else 2



def cmd_extensions(args):
    from .extensions import discover_plugins
    reg = discover_plugins()
    if getattr(args, "json", False):
        print(json.dumps({"plugins": reg.list(), "errors": reg.errors}, indent=2, sort_keys=True))
        return 0
    print(f"{'PLUGIN':24} {'API':4} {'VERSION':10} TITLE")
    for row in reg.list():
        print(f"{row['plugin_id']:24} {row['api_version']:4} {row['version']:10} {row['title']}")
    for err in reg.errors:
        print(f"ERROR {err['source']}: {err['error']}", file=sys.stderr)
    return 1 if reg.errors else 0


def _lab_manager(args):
    from .lab import LabManager
    return LabManager(getattr(args, "home", None))


def _print_job(job):
    print(json.dumps({k: job.get(k) for k in (
        "id", "experiment_id", "plugin_id", "study_id", "split", "kind", "status",
        "error", "protocol_sha256", "result_sha256", "recovered", "reproduction",
    )}, indent=2, sort_keys=True))
    print("job_dir:", job.get("job_dir"))


def cmd_lab_new(args):
    mgr = _lab_manager(args)
    options = json.loads(args.options) if args.options else {}
    exp = mgr.create_experiment({
        "plugin_id": args.plugin, "study_id": args.study_id, "title": args.title,
        "description": args.description or "", "options": options,
        "experiment_id": args.experiment_id,
    })
    print(json.dumps(exp, indent=2, sort_keys=True))
    return 0


def cmd_lab_freeze(args):
    mgr = _lab_manager(args)
    exp = mgr.freeze_experiment(args.experiment)
    print(json.dumps({"id": exp["id"], "frozen": exp["frozen"],
                      "protocol_sha256": exp["protocol_sha256"]}, indent=2, sort_keys=True))
    return 0


def _wait_job(mgr, job_id, timeout=1800):
    import time
    deadline = time.time() + timeout
    while True:
        job = mgr.inspect_job(job_id)
        if job["status"] not in ("queued", "running"):
            return job
        if time.time() > deadline:
            raise TimeoutError(f"timed out waiting for job {job_id}")
        time.sleep(0.2)


def cmd_lab_run(args):
    mgr = _lab_manager(args)
    job = mgr.create_job({"experiment_id": args.experiment, "split": args.split,
                          "reproduce_of": getattr(args, "reproduce_of", None)})
    if not getattr(args, "no_wait", False):
        job = _wait_job(mgr, job["id"])
    _print_job(job)
    return 0 if job["status"] in ("completed", "running", "queued", "interrupted") else 2


def cmd_lab_reproduce(args):
    mgr = _lab_manager(args)
    job = mgr.reproduce_job(args.job)
    if not getattr(args, "no_wait", False):
        job = _wait_job(mgr, job["id"])
    _print_job(job)
    return 0 if job["status"] in ("completed", "running", "queued") else 2


def cmd_lab_jobs(args):
    mgr = _lab_manager(args)
    for row in mgr.list_jobs():
        print(f"{row.get('id'):26} {row.get('status',''):14} {row.get('split',''):12} {row.get('study_id','')} {row.get('kind','')}")
    return 0


def cmd_lab_inspect(args):
    _print_job(_lab_manager(args).inspect_job(args.job))
    return 0


def cmd_lab_cancel(args):
    _print_job(_lab_manager(args).cancel_job(args.job))
    return 0


def cmd_lab_verify(args):
    result = _lab_manager(args).verify_job(args.job)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["verified"] else 2


def cmd_lab_export(args):
    result = _lab_manager(args).export_job(args.job, args.out)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def cmd_lab_compare(args):
    result = _lab_manager(args).compare_jobs(args.a, args.b)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["scientific_equal"] else 2


def build_parser():
    p = argparse.ArgumentParser(prog="workbench", description="IEL Research Workbench v1")
    sub = p.add_subparsers(dest="command", required=True)

    q = sub.add_parser("registry", help="list the unified experiment registry")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_registry)

    q = sub.add_parser("doctor", help="check environment and optional dependencies")
    q.set_defaults(func=cmd_doctor)

    q = sub.add_parser("run", help="freeze and execute an experiment")
    q.add_argument("--experiment", required=True)
    q.add_argument("--config")
    q.add_argument("--out")
    q.add_argument("--data-dir")
    q.add_argument("--no-execute", action="store_true")
    q.set_defaults(func=cmd_run)

    q = sub.add_parser("reproduce", help="execute and compare against archived artifacts")
    q.add_argument("--experiment", required=True)
    q.add_argument("--config")
    q.add_argument("--out")
    q.add_argument("--data-dir")
    q.set_defaults(func=cmd_run)

    q = sub.add_parser("human", help="run the retrospective E-TRIALS benchmark")
    q.add_argument("--data-dir")
    q.add_argument("--out")
    q.set_defaults(func=cmd_human)

    q = sub.add_parser("compare", help="compare result artifacts from runs")
    q.add_argument("run", nargs="+")
    q.set_defaults(func=cmd_compare)

    q = sub.add_parser("export", help="export a reproducibility package")
    q.add_argument("--run", required=True)
    q.add_argument("--out")
    q.set_defaults(func=cmd_export)

    q = sub.add_parser("learners", help="list learner adapters")
    q.set_defaults(func=cmd_learners)

    q = sub.add_parser("learner-demo", help="execute a learner adapter")
    q.add_argument("--learner", default="iel-bank")
    q.set_defaults(func=cmd_learner_demo)

    q = sub.add_parser("extensions", help="list discovered experiment plugins")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_extensions)

    q = sub.add_parser("serve", help="start the local research interface")
    q.add_argument("--port", type=int, default=8765)
    q.add_argument("--host", default="127.0.0.1")
    q.add_argument("--home")
    q.set_defaults(func=lambda args: __import__("workbench.server", fromlist=["serve"]).serve(
        args.host, args.port,
        __import__("workbench.lab", fromlist=["LabManager"]).LabManager(args.home) if args.home else None))

    q = sub.add_parser("lab-new", help="create a plugin experiment draft")
    q.add_argument("--plugin", required=True)
    q.add_argument("--study-id", required=True)
    q.add_argument("--title", required=True)
    q.add_argument("--description", default="")
    q.add_argument("--options", help="JSON object of plugin options")
    q.add_argument("--experiment-id")
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_new)

    q = sub.add_parser("lab-freeze", help="freeze an experiment protocol")
    q.add_argument("--experiment", required=True)
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_freeze)

    q = sub.add_parser("lab-run", help="start (and optionally wait for) a frozen study job")
    q.add_argument("--experiment", required=True)
    q.add_argument("--split", default="development", choices=["development", "confirmation"])
    q.add_argument("--reproduce-of")
    q.add_argument("--no-wait", action="store_true")
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_run)

    q = sub.add_parser("lab-reproduce", help="rerun a completed job and compare scientific content")
    q.add_argument("--job", required=True)
    q.add_argument("--no-wait", action="store_true")
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_reproduce)

    q = sub.add_parser("lab-jobs", help="list platform jobs")
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_jobs)

    q = sub.add_parser("lab-inspect", help="inspect a platform job")
    q.add_argument("--job", required=True)
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_inspect)

    q = sub.add_parser("lab-cancel", help="cancel a running job with SIGINT")
    q.add_argument("--job", required=True)
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_cancel)

    q = sub.add_parser("lab-verify", help="verify a platform job manifest and protocol")
    q.add_argument("--job", required=True)
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_verify)

    q = sub.add_parser("lab-export", help="export a verified platform job package")
    q.add_argument("--job", required=True)
    q.add_argument("--out")
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_export)

    q = sub.add_parser("lab-compare", help="compare two platform jobs' scientific content")
    q.add_argument("a")
    q.add_argument("b")
    q.add_argument("--home")
    q.set_defaults(func=cmd_lab_compare)

    q = sub.add_parser("acceptance", help="run tests and a reference experiment")
    q.set_defaults(func=cmd_acceptance)
    check = sub.add_parser("verify", help="verify original run against a saved manifest digest")
    check.add_argument("--run", required=True)
    check.add_argument("--sha256", required=True)
    check.set_defaults(func=cmd_verify)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
