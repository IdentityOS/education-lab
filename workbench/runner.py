"""Execute a frozen workbench configuration and record provenance."""
from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import config as configlib
from . import registry
from .util import (
    canonical_json,
    git_commit,
    git_dirty,
    package_versions,
    read_json,
    run_command,
    sha256_file,
    write_json,
)

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "runs"


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _stage(src: Path, dst: Path, names: list[str]) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = src / name
        if path.exists():
            shutil.copy2(path, dst / name)


def _scientific_content_sha256(path: Path) -> str:
    """Hash the scientific content, not the wall-clock time or library versions.

    Environment versions are recorded in the manifest and in the artifact. They
    legitimately differ across machines, so they are excluded from the content
    comparison; every estimated quantity and gate remains included.
    """
    data = read_json(path)
    data.pop("elapsed", None)
    data.pop("versions", None)
    return __import__("hashlib").sha256(canonical_json(data).encode()).hexdigest()


def scientific_close_enough(left, right, path="", tol=1e-6):
    """Compare scientific content; allow tiny float drift across library versions."""
    if isinstance(left, dict) and isinstance(right, dict):
        if set(left) != set(right):
            return False, {"path": path, "reason": "keys differ"}
        max_diff = 0.0
        for key in sorted(left):
            ok, diff = scientific_close_enough(left[key], right[key], f"{path}/{key}", tol)
            if not ok:
                return ok, diff
            max_diff = max(max_diff, diff.get("max_abs_difference", 0.0))
        return True, {"max_abs_difference": max_diff, "tolerance": tol}
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            return False, {"path": path, "reason": "lengths differ"}
        max_diff = 0.0
        for index, (a, b) in enumerate(zip(left, right)):
            ok, diff = scientific_close_enough(a, b, f"{path}[{index}]", tol)
            if not ok:
                return ok, diff
            max_diff = max(max_diff, diff.get("max_abs_difference", 0.0))
        return True, {"max_abs_difference": max_diff, "tolerance": tol}
    if isinstance(left, bool) or isinstance(right, bool):
        if isinstance(left, bool) and isinstance(right, bool) and left == right:
            return True, {"max_abs_difference": 0.0, "tolerance": tol}
        return False, {"path": path, "reason": "values differ"}
    if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
        if left == right:
            return True, {"max_abs_difference": 0.0, "tolerance": tol}
        return False, {"path": path, "reason": "values differ"}
    difference = abs(float(left) - float(right))
    if difference <= tol:
        return True, {"max_abs_difference": difference, "tolerance": tol}
    return False, {"path": path, "reason": "numeric drift exceeds tolerance", "difference": difference}


def _run_009(run_dir: Path, work: Path, log: list) -> dict:
    _stage(REPO / "research" / "iel009", work, ["policy_recovery.py", "test_policy_recovery.py"])
    tests = run_command([sys.executable, "-m", "unittest", "-v", "test_policy_recovery.py"], work, timeout=120)
    log.append(tests)
    if tests["returncode"] != 0:
        return {"status": "failed", "stage": "tests", "detail": tests["stderr"][-2000:]}
    frozen = work / "frozen.new.json"
    scored = work / "scored.new.json"
    pred = run_command([sys.executable, "policy_recovery.py", "predict", str(frozen)], work, timeout=300,
                       env={"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
    log.append(pred)
    if pred["returncode"] != 0:
        return {"status": "failed", "stage": "predict", "detail": pred["stderr"][-2000:]}
    digest = sha256_file(frozen)
    score = run_command(
        [sys.executable, "policy_recovery.py", "score", str(frozen), "--expected-sha", digest, "--out", str(scored)],
        work, timeout=120, env={"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
    )
    log.append(score)
    if score["returncode"] != 0:
        return {"status": "failed", "stage": "score", "detail": score["stderr"][-2000:]}
    new = read_json(scored)
    archived = read_json(REPO / "research" / "iel009" / "scored.json")
    reference = REPO / "research" / "iel009" / "frozen.json"
    agreement = {k: bool(new["gates"].get(k) == archived["gates"].get(k)) for k in archived["gates"]}
    def without(data, field):
        return {k: v for k, v in data.items() if k != field}

    scored_ok, scored_diff = scientific_close_enough(without(new, "frozen_sha256"), without(archived, "frozen_sha256"))
    frozen_ok, frozen_diff = scientific_close_enough(without(read_json(frozen), "environment"),
                                          without(read_json(reference), "environment"))
    matches = (
        archived["frozen_sha256"] == sha256_file(reference)
        and new["frozen_sha256"] == digest
        and scored_ok
        and frozen_ok
    )
    out = run_dir / "results.json"
    write_json(out, {"frozen_sha256": digest, "scored": new, "archived_gates": archived["gates"],
                     "scientific_agreement": matches, "gate_agreement": agreement,
                     "all_gates_agree": all(agreement.values()),
                     "numeric_comparison": {"scored": scored_diff, "frozen": frozen_diff}})
    return {"status": "completed" if matches else "disagreement", "gates": new["gates"],
            "frozen_sha256": digest, "gate_agreement": agreement}


def _run_010(run_dir: Path, work: Path, log: list) -> dict:
    _stage(REPO / "research" / "iel010", work, ["discovery.py", "confirm.py", "test_discovery.py"])
    env = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    tests = run_command([sys.executable, "-m", "unittest", "-v", "test_discovery.py"], work, env=env, timeout=120)
    log.append(tests)
    if tests["returncode"] != 0:
        return {"status": "failed", "stage": "tests", "detail": tests["stderr"][-2000:]}
    disc = run_command([sys.executable, "discovery.py"], work, env=env, timeout=300)
    log.append(disc)
    if disc["returncode"] != 0:
        return {"status": "failed", "stage": "discovery", "detail": disc["stderr"][-2000:]}
    conf = run_command([sys.executable, "confirm.py"], work, env=env, timeout=300)
    log.append(conf)
    if conf["returncode"] != 0:
        return {"status": "failed", "stage": "confirmation", "detail": conf["stderr"][-2000:]}
    discovery = read_json(work / "results.json")
    confirmation = read_json(work / "confirmation.json")
    summary = {
        "discovery_gates": discovery["gates"],
        "confirmation": {bank: {"gates": confirmation[bank]["gates"], "best": confirmation[bank]["best_qualifying"],
                                "savings": confirmation[bank]["savings"]} for bank in ("H", "L")},
    }
    (run_dir / "results.json").write_text(canonical_json(summary), encoding="utf-8")
    for name in ("results.json", "confirmation.json"):
        shutil.copy2(work / name, run_dir / ("discovery-" + name if name == "results.json" else name))
    # No full reference archive in git. Require the published verdicts
    # AND byte equality from a second clean execution on this machine.
    repeat = work / "repeat"
    _stage(work, repeat, ["discovery.py", "confirm.py"])
    for script in ("discovery.py", "confirm.py"):
        check = run_command([sys.executable, script], repeat, env=env, timeout=300)
        log.append(check)
        if check["returncode"]:
            return {"status": "failed", "stage": "repeat " + script}
    stable = all(sha256_file(work / name) == sha256_file(repeat / name)
                 for name in ("results.json", "confirmation.json"))
    expected = (
        discovery["gates"] == dict(accuracy=True, efficiency=False, certificate=True)
        and discovery["best_qualifying"] == "sign_mi"
        and abs(discovery["groups"]["eligible"]["sign_mi"]["correct"] - .995) < .01
        and len(discovery["certificates"]) == 4
        and confirmation["H"]["gates"] == dict(accuracy=True, efficiency=False, wrong_sign=True, ood_wrong_sign=True)
        and confirmation["L"]["gates"] == dict(accuracy=True, efficiency=True, wrong_sign=True, ood_wrong_sign=False)
        and abs(confirmation["L"]["groups"]["stress"]["sign_mi"]["wrong"] - .30) < .02
    )
    return {"status": "completed" if stable and expected else "disagreement",
            "repeat_equal": stable, "published_checks": expected, **summary}


def _run_011(run_dir: Path, work: Path, log: list) -> dict:
    stage = work / "repo" / "research" / "iel011"
    docs = work / "repo" / "docs" / "research"
    stage.mkdir(parents=True)
    docs.mkdir(parents=True)
    _stage(REPO / "research" / "iel011", stage,
           ["core.py", "scenarios.py", "runner.py", "confirm.py", "test_core.py", "PROTOCOL.sha256"])
    shutil.copy2(REPO / "docs" / "research" / "IEL-011-PROTOCOL.md", docs / "IEL-011-PROTOCOL.md")
    env = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    tests = run_command([sys.executable, "-m", "unittest", "-v", "test_core.py"], stage, env=env, timeout=120)
    log.append(tests)
    if tests["returncode"] != 0:
        return {"status": "failed", "stage": "tests", "detail": tests["stderr"][-2000:]}
    run = run_command([sys.executable, "confirm.py"], stage, env=env, timeout=600)
    log.append(run)
    if run["returncode"] != 0:
        return {"status": "failed", "stage": "confirmation", "detail": run["stderr"][-2000:]}
    produced = stage / "results.json"
    shutil.copy2(produced, run_dir / "results.json")
    canonical = _scientific_content_sha256(produced)
    committed = REPO / "research" / "iel011" / "results.json"
    committed_canonical = _scientific_content_sha256(committed)
    data = read_json(produced)
    return {
        "status": "completed" if canonical == committed_canonical else "canonical_disagreement",
        "gates": data["gates"],
        "scientific_content_sha256_without_environment": canonical,
        "committed_scientific_content_sha256_without_environment": committed_canonical,
        "environment": data.get("versions"),
        "note": "Content hash excludes elapsed time and library versions; those are recorded separately and may differ across machines.",
    }


def _run_human(run_dir: Path, cfg: dict, log: list) -> dict:
    from .human.etrials import run_benchmark

    data_dir = cfg.get("parameters", {}).get("data_dir") or os.environ.get("ETRIALS_DATA_DIR")
    if not data_dir:
        return {"status": "blocked", "reason": "set parameters.data_dir or ETRIALS_DATA_DIR to the E-TRIALS download directory"}
    results = run_benchmark(Path(data_dir), run_dir)
    return {"status": "completed", "benchmark": results["benchmark_id"], "evidence_class": results["evidence_class"],
            "methods": {k: v["sign_accuracy_material"] for k, v in results["methods"].items()}}


def _run_external(experiment_id: str, run_dir: Path, log: list) -> dict:
    script = REPO / "scripts" / "reproduce_historical.sh"
    if not script.exists():
        return {"status": "blocked", "reason": "historical reproduction script not present"}
    result = run_command(["bash", str(script), experiment_id], REPO, timeout=1800)
    log.append(result)
    if result["returncode"] != 0:
        status = "blocked" if result["returncode"] == 3 else "failed"
        return {"status": status, "returncode": result["returncode"],
                "detail": (result["stderr"] or result["stdout"])[-3000:]}
    (run_dir / "historical.log").write_text(result["stdout"] + "\n" + result["stderr"], encoding="utf-8")
    return {"status": "completed", "returncode": 0, "detail": result["stdout"][-3000:]}


def run_experiment(
    experiment_id: str,
    config_path: Path | str | None = None,
    out_dir: Path | str | None = None,
    execute: bool = True,
    data_dir: Path | str | None = None,
) -> dict:
    exp = registry.get(experiment_id)
    cfg = configlib.load(config_path) if config_path else configlib.default_config(
        experiment_id, "human" if experiment_id.startswith("ETRIALS") else "synthetic"
    )
    if data_dir:
        cfg.setdefault("parameters", {})["data_dir"] = str(data_dir)
    if cfg.get("experiment_id") != experiment_id:
        raise ValueError("configuration experiment_id differs from requested experiment")
    if execute and experiment_id in {"IEL-009", "IEL-010", "IEL-011", "ETRIALS-RETRO-1"}:
        human = experiment_id == "ETRIALS-RETRO-1"
        fixed = configlib.default_config(experiment_id, "human" if human else "synthetic")
        if human and "data_dir" in cfg.get("parameters", {}):
            fixed["parameters"]["data_dir"] = cfg["parameters"]["data_dir"]
        if any(cfg.get(k) != fixed[k] for k in ("seed", "mode", "parameters", "evaluation")):
            raise ValueError("fixed protocol cannot execute custom settings")
    run_dir = Path(out_dir) if out_dir else RUNS / f"{_utc()}-{experiment_id}"
    if run_dir.exists():
        raise FileExistsError(f"run directory exists: {run_dir}")
    run_dir.mkdir(parents=True)
    frozen, digest = configlib.freeze(cfg, run_dir)
    work = run_dir / "work"
    work.mkdir()
    log = []
    started = datetime.now(timezone.utc).isoformat()
    if execute:
        try:
            if experiment_id == "IEL-009":
                outcome = _run_009(run_dir, work, log)
            elif experiment_id == "IEL-010":
                outcome = _run_010(run_dir, work, log)
            elif experiment_id == "IEL-011":
                outcome = _run_011(run_dir, work, log)
            elif experiment_id == "ETRIALS-RETRO-1":
                outcome = _run_human(run_dir, frozen, log)
            elif exp["reproducibility"]["tier"].startswith("R1"):
                outcome = _run_external(experiment_id, run_dir, log)
            else:
                outcome = {"status": "blocked", "reason": exp["results"]["limitations"]}
        except KeyboardInterrupt:
            outcome = {"status": "interrupted", "reason": "execution was interrupted; partial outputs are hashed but are not a completed run"}
    else:
        outcome = {"status": "frozen_only", "reason": "--no-execute requested"}
    finished = datetime.now(timezone.utc).isoformat()
    manifest = {
        "run_id": run_dir.name,
        "experiment_id": experiment_id,
        "status": outcome.get("status"),
        "started_at": started,
        "finished_at": finished,
        "config_sha256": digest,
        "evidence_class": exp["evidence_class"],
        "protocol": exp["protocol"],
        "registry_entry_sha256": __import__("hashlib").sha256(canonical_json(exp).encode()).hexdigest(),
        "git_commit": git_commit(REPO),
        "git_dirty": git_dirty(REPO),
        "environment": package_versions(),
        "execution": exp["execution"],
        "outcome": outcome,
        "command_log": log,
        "outputs": {},
        "limitations": exp["results"]["limitations"],
    }
    (run_dir / "report.md").write_text(_report(exp, frozen, manifest), encoding="utf-8")
    # Hash every artifact except the manifest itself.
    for path in sorted(run_dir.rglob("*")):
        if path.is_file() and path != run_dir / "manifest.json":
            manifest["outputs"][str(path.relative_to(run_dir))] = sha256_file(path)
    write_json(run_dir / "manifest.json", manifest)
    return {"run_dir": str(run_dir), "manifest": manifest, "config": frozen}


def _report(exp, cfg, manifest) -> str:
    lines = [
        f"# Workbench run: {exp['id']} — {exp['title']}",
        "",
        f"- Status: **{manifest['status']}**",
        f"- Evidence class: {manifest['evidence_class']}",
        f"- Config SHA-256: `{manifest['config_sha256']}`",
        f"- Git commit: `{manifest['git_commit']}`" + (" (dirty)" if manifest["git_dirty"] else ""),
        f"- Run directory: `{manifest['run_id']}`",
        "",
        "## Question",
        "",
        exp["question"],
        "",
        "## Hypothesis",
        "",
        exp["hypothesis"],
        "",
        "## Execution",
        "",
        f"```sh\n{exp['execution']['command']}\n```",
        "",
        f"Expected runtime (registry): {exp['execution']['expected_runtime_sec']} s",
        "",
        "## Outcome",
        "",
        "```json",
        json.dumps(manifest["outcome"], indent=2, sort_keys=True)[:8000],
        "```",
        "",
        "## Limitations",
        "",
    ]
    lines += [f"- {x}" for x in exp["results"]["limitations"].split("; ")]
    lines += [
        "",
        "## Reproduction",
        "",
        "```sh",
        f"python -m workbench reproduce --experiment {exp['id']} --out <new-directory>",
        "```",
        "",
        "Completion records execution. Check the experiment-specific comparisons and failed gates separately; it is not external independent reproduction or human validation.",
    ]
    return "\n".join(lines) + "\n"
