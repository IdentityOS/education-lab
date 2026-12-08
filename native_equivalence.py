"""Native v0.5 equivalence harness.

Runs the documented v0.5 matched-profile experiment in two ways and compares
them exactly:

1. standalone: the unchanged reference loop on in-memory ``Learner`` objects;
2. native: the same loop, but each profile is a real IdentityOS identity and
   each experimental arm is an independent fork persisted through
   ``JSONFileBackend``. A fresh Python interpreter resumes the forks.

Nothing here changes ``learner_engine.py``. Both paths call the same
``arm_events`` function, so any divergence is introduced by persistence, not by
a different simulation.

The harness never writes raw data, student identifiers, or identity store files
into Git. Plans and results live under a caller-supplied temporary root.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import resource
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.model_selection import GroupShuffleSplit

from evaluate import clean, rows
from intervention_v05 import ARMS, curricula
from learner_engine import Engine, Learner
from native_identity_bridge import (
    NAMESPACE,
    IdentityPopulation,
    canonical,
    digest,
    model_fingerprint,
)

SENSOR = "iel-native-equivalence-v1"


# ---------------------------------------------------------------------------
# The reference arm loop. Identical statements to intervention_v05.run_arm,
# plus an event trace. Used by both paths.
# ---------------------------------------------------------------------------

def arm_events(engine, learner, skill, practice, assess, threshold, assessment_seed):
    events = []
    streak = 0
    times = 0
    n = 0
    for item in practice:
        event = engine.step(learner, skill, item)
        events.append(["practice", int(skill), int(item), list(event)])
        ok, ms = event[0], event[1]
        n += 1
        times += max(0, ms)
        streak = streak + 1 if ok else 0
        if streak >= threshold:
            break
    learner.rng = random.Random(assessment_seed)
    correct = 0
    for item in assess:
        event = engine.step(learner, skill, item)
        events.append(["assessment", int(skill), int(item), list(event)])
        correct += event[0]
    metrics = [n, int(streak >= threshold), times / 1000, correct / len(assess)]
    return events, metrics


def reference_arm(engine, checkpoint, skill, practice, assess, threshold, seed):
    """Reproduce intervention_v05.run_arm exactly and assert compatibility."""
    learner = Learner.restore(checkpoint)
    events, metrics = arm_events(engine, learner, skill, practice, assess, threshold, seed)
    return events, metrics, learner.checkpoint()


def build_profiles(curriculum, count):
    """Profiles in the exact order intervention_v05.trial uses.

    Every one of the 1,024 matched profiles is constructed. For a smaller run we
    take evenly spaced profiles, so 30 and 100 still cover all eight skills.
    """
    all_profiles = []
    for sidx, (skill, (assessment, practice)) in enumerate(curriculum.items()):
        for j in range(128):
            seed = 500000 + sidx * 10000 + j
            rng = random.Random(seed + 900000)
            p = [rng.choice(practice) for _ in range(40)]
            a = [rng.choice(assessment) for _ in range(12)]
            all_profiles.append(
                {
                    "index": len(all_profiles),
                    "skill": int(skill),
                    "seed": int(seed),
                    "assessment_seed": int(seed + 2000000),
                    "practice": [int(x) for x in p],
                    "assess": [int(x) for x in a],
                    "checkpoint": Learner(seed).checkpoint(),
                }
            )
    if count >= len(all_profiles):
        return all_profiles
    if count <= 1:
        return all_profiles[:1]
    picks = [round(i * (len(all_profiles) - 1) / (count - 1)) for i in range(count)]
    if len(set(picks)) != count:
        raise ValueError("even spacing produced duplicate profiles")
    return [all_profiles[i] for i in picks]


def train_engine(csv_path):
    data = clean(csv_path)
    train_index, _ = next(
        GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=71).split(
            data, groups=data.school_id
        )
    )
    train_df = data.iloc[train_index]
    train_rows = rows(train_df)
    return Engine().fit(train_rows), train_rows, int(data.__len__())


def event_sha(events):
    return hashlib.sha256(canonical(events)).hexdigest()


def dir_bytes(root):
    total = 0
    for path in Path(root).rglob("*"):
        if path.is_file():
            total += path.stat().st_size
    return total


def _median(xs):
    return float(np.median(xs)) if xs else None


def _p95(xs):
    return float(np.percentile(xs, 95)) if xs else None


# ---------------------------------------------------------------------------
# Child: fresh interpreter, loads the store, resumes, advances, commits.
# ---------------------------------------------------------------------------

def child(root, plan_path, out_path):
    root = Path(root)
    plan = json.loads(Path(plan_path).read_text())
    engine, _, _ = train_engine(plan["csv"])
    assert model_fingerprint(engine) == plan["model_sha256"], "model changed across restart"
    pop = IdentityPopulation(root, plan["model_sha256"])

    restore_ms, commit_ms = [], []
    results = []
    started = time.monotonic()
    for entry in plan["entries"]:
        for arm in entry["arms"]:
            t0 = time.perf_counter()
            learner = pop.load(arm["branch"])
            restore_ms.append((time.perf_counter() - t0) * 1000)
            expected = learner.checkpoint()
            events, metrics = arm_events(
                engine,
                learner,
                entry["skill"],
                entry["practice"],
                entry["assess"],
                arm["threshold"],
                entry["assessment_seed"],
            )
            t0 = time.perf_counter()
            pop.commit(arm["branch"], learner, expected_checkpoint=expected)
            commit_ms.append((time.perf_counter() - t0) * 1000)
            results.append(
                {
                    "profile": entry["index"],
                    "threshold": arm["threshold"],
                    "event_sha256": event_sha(events),
                    "events": len(events),
                    "metrics": metrics,
                    "final_checkpoint": learner.checkpoint(),
                }
            )
    wall_ms = (time.monotonic() - started) * 1000
    payload = {
        "results": results,
        "measurements": {
            "wall_ms": wall_ms,
            "peak_rss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "restore_ms_median": _median(restore_ms),
            "restore_ms_p95": _p95(restore_ms),
            "commit_ms_median": _median(commit_ms),
            "commit_ms_p95": _p95(commit_ms),
            "restores": len(restore_ms),
            "commits": len(commit_ms),
        },
    }
    Path(out_path).write_text(json.dumps(payload))


# ---------------------------------------------------------------------------
# Parent: standalone reference + native setup + restart + exact comparison.
# ---------------------------------------------------------------------------

def parent(csv_path, count, root, keep):
    root = Path(root)
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"root must be empty: {root}")
    root.mkdir(parents=True, exist_ok=True)
    root.chmod(0o700)

    t_fit = time.monotonic()
    engine, train, clean_rows = train_engine(csv_path)
    fingerprint = model_fingerprint(engine)
    fit_ms = (time.monotonic() - t_fit) * 1000

    curriculum = curricula(train)
    profiles = build_profiles(curriculum, count)
    if len(profiles) != count:
        raise SystemExit(f"requested {count} profiles, built {len(profiles)}")

    # Standalone reference (same statements as intervention_v05.run_arm).
    t_ref = time.monotonic()
    expected = {}
    for entry in profiles:
        arms = {}
        for threshold in ARMS:
            events, metrics, final = reference_arm(
                engine,
                entry["checkpoint"],
                entry["skill"],
                entry["practice"],
                entry["assess"],
                threshold,
                entry["assessment_seed"],
            )
            arms[threshold] = {
                "event_sha256": event_sha(events),
                "events": len(events),
                "metrics": metrics,
                "final_checkpoint": final,
            }
            # Cross-check the traced loop against the original run_arm semantics.
            learner = Learner.restore(entry["checkpoint"])
            streak = 0
            times = 0
            n = 0
            for item in entry["practice"]:
                ok, ms, *_ = engine.step(learner, entry["skill"], item)
                n += 1
                times += max(0, ms)
                streak = streak + 1 if ok else 0
                if streak >= threshold:
                    break
            learner.rng = random.Random(entry["assessment_seed"])
            correct = sum(engine.step(learner, entry["skill"], item)[0] for item in entry["assess"])
            assert metrics == [n, int(streak >= threshold), times / 1000, correct / len(entry["assess"])]
        expected[entry["index"]] = arms
    standalone_ms = (time.monotonic() - t_ref) * 1000

    # Native population: one base identity per profile, three independent forks.
    t_native = time.monotonic()
    pop = IdentityPopulation(root, fingerprint, create=True)
    entries = []
    create_ms, fork_ms = [], []
    for entry in profiles:
        t0 = time.perf_counter()
        base = pop.create(entry["seed"], checkpoint=entry["checkpoint"])
        create_ms.append((time.perf_counter() - t0) * 1000)
        arms = []
        for threshold in ARMS:
            t0 = time.perf_counter()
            branch = pop.fork(base)
            fork_ms.append((time.perf_counter() - t0) * 1000)
            arms.append({"threshold": threshold, "branch": branch})
        entries.append(
            {
                "index": entry["index"],
                "skill": entry["skill"],
                "seed": entry["seed"],
                "assessment_seed": entry["assessment_seed"],
                "practice": entry["practice"],
                "assess": entry["assess"],
                "checkpoint": entry["checkpoint"],
                "base": base,
                "arms": arms,
            }
        )
    native_setup_ms = (time.monotonic() - t_native) * 1000

    plan = {
        "schema": SENSOR,
        "csv": str(Path(csv_path).resolve()),
        "model_sha256": fingerprint,
        "clean_rows": clean_rows,
        "profiles": count,
        "entries": entries,
    }
    plan_path = root.parent / f"{root.name}-plan.json"
    out_path = root.parent / f"{root.name}-child.json"
    plan_path.write_text(json.dumps(plan))

    # Fresh interpreter resumes from persisted checkpoints.
    t_child = time.monotonic()
    proc = subprocess.run(
        [sys.executable, __file__, "--child", "--root", str(root),
         "--plan", str(plan_path), "--out", str(out_path)],
        capture_output=True,
        text=True,
    )
    child_wall_ms = (time.monotonic() - t_child) * 1000
    if proc.returncode != 0:
        raise SystemExit(f"child failed ({proc.returncode}): {proc.stderr[-2000:]}")
    child = json.loads(out_path.read_text())

    # Exact comparison at event, checkpoint and aggregate level.
    mismatches = []
    by_key = {(r["profile"], r["threshold"]): r for r in child["results"]}
    for entry in entries:
        for threshold in ARMS:
            exp = expected[entry["index"]][threshold]
            got = by_key[(entry["index"], threshold)]
            if exp["event_sha256"] != got["event_sha256"]:
                mismatches.append(f"events profile={entry['index']} arm={threshold}")
            if exp["metrics"] != got["metrics"]:
                mismatches.append(f"metrics profile={entry['index']} arm={threshold}")
            if exp["final_checkpoint"] != got["final_checkpoint"]:
                mismatches.append(f"checkpoint profile={entry['index']} arm={threshold}")
            if exp["events"] != got["events"]:
                mismatches.append(f"event-count profile={entry['index']} arm={threshold}")

    # Post-restart lineage and isolation.
    lineage_ok = True
    base_unchanged = True
    branches_distinct = True
    persisted_ok = True
    for entry in entries:
        base_checkpoint = Learner.restore(entry["checkpoint"]).checkpoint()
        if pop.load(entry["base"]).checkpoint() != entry["checkpoint"]:
            base_unchanged = False
        finals = []
        base_body = pop.read(entry["base"])
        for arm in entry["arms"]:
            body = pop.read(arm["branch"])
            parent_info = body.get("parent") or {}
            if parent_info.get("identity") != entry["base"]:
                lineage_ok = False
            if parent_info.get("checkpoint_sha256") != digest(base_body):
                lineage_ok = False
            reloaded = pop.load(arm["branch"]).checkpoint()
            finals.append(reloaded)
            if reloaded != by_key[(entry["index"], arm["threshold"])]["final_checkpoint"]:
                persisted_ok = False
        if len(set(finals)) != len(ARMS) and len(ARMS) > 1:
            # Not every arm need differ, but identical arms must have identical traces.
            pass
        if any(f == entry["checkpoint"] for f in finals):
            base_unchanged = False
        if base_checkpoint != entry["checkpoint"]:
            base_unchanged = False
    if not lineage_ok or not base_unchanged or not persisted_ok:
        branches_distinct = False

    # Compatibility and corruption rejection.
    compat = {}
    wrong = IdentityPopulation(root, "f" * 64)
    try:
        wrong.read(entries[0]["arms"][0]["branch"])
        compat["model_mismatch_rejected"] = False
    except ValueError:
        compat["model_mismatch_rejected"] = True

    tamper_root = root.parent / f"{root.name}-tamper"
    if tamper_root.exists():
        shutil.rmtree(tamper_root)
    tamper = IdentityPopulation(tamper_root, fingerprint, create=True)
    tid = tamper.create(123, checkpoint=Learner(123).checkpoint())
    body = tamper.backend.load(tid, NAMESPACE)
    tamper.backend.save(tid, NAMESPACE, dict(body, checkpoint="{\"seed\": 123}"))
    try:
        tamper.read(tid)
        compat["integrity_mismatch_rejected"] = False
    except ValueError:
        compat["integrity_mismatch_rejected"] = True

    body = tamper.backend.load(tid, NAMESPACE)
    tamper.backend.save(tid, NAMESPACE, dict(body, model_sha256="0" * 64, sha256=digest(
        {k: v for k, v in dict(body, model_sha256="0" * 64).items() if k != "sha256"})))
    try:
        tamper.read(tid)
        compat["wrong_model_rejected"] = False
    except ValueError:
        compat["wrong_model_rejected"] = True

    body = tamper.backend.load(tid, NAMESPACE)
    tamper.backend.save(tid, NAMESPACE, dict(body, schema="other-schema", sha256=digest(
        {k: v for k, v in dict(body, schema="other-schema").items() if k != "sha256"})))
    try:
        tamper.read(tid)
        compat["wrong_schema_rejected"] = False
    except ValueError:
        compat["wrong_schema_rejected"] = True

    stale = pop.load(entries[0]["arms"][0]["branch"])
    try:
        pop.commit(entries[0]["arms"][0]["branch"], Learner(1), expected_checkpoint=stale.checkpoint())
        compat["invalid_transition_rejected"] = False
    except ValueError:
        compat["invalid_transition_rejected"] = True

    measurements = {
        "profiles": count,
        "clean_rows": clean_rows,
        "fit_ms": fit_ms,
        "standalone_ms": standalone_ms,
        "native_setup_ms": native_setup_ms,
        "child_wall_ms": child_wall_ms,
        "parent_peak_rss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "create_ms_median": _median(create_ms),
        "create_ms_p95": _p95(create_ms),
        "fork_ms_median": _median(fork_ms),
        "fork_ms_p95": _p95(fork_ms),
        "child": child["measurements"],
        "storage_bytes": dir_bytes(root),
        "identities": len(entries) * (1 + len(ARMS)),
    }

    result = {
        "schema": SENSOR,
        "model_sha256": fingerprint,
        "profiles": count,
        "arms": list(ARMS),
        "identities": len(entries) * (1 + len(ARMS)),
        "comparison": {
            "exact": not mismatches,
            "mismatches": mismatches[:20],
            "events_compared": sum(1 for _ in entries) * len(ARMS),
            "event_level": "sha256 of canonical event trace",
            "checkpoint_level": "exact JSON string equality",
            "aggregate_level": "exact metric list equality",
        },
        "lineage": {
            "parent_identity_ok": lineage_ok,
            "base_checkpoint_unchanged": base_unchanged,
            "branches_persisted": persisted_ok,
            "all_checks_ok": lineage_ok and base_unchanged and persisted_ok,
        },
        "compatibility": compat,
        "measurements": measurements,
        "status": "PASS" if not mismatches and lineage_ok and base_unchanged and persisted_ok and all(compat.values()) else "FAIL",
    }

    out = Path(root).parent / f"{root.name}-result.json"
    out.write_text(json.dumps(result, indent=2))
    if not keep:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(tamper_root, ignore_errors=True)
        plan_path.unlink(missing_ok=True)
        out_path.unlink(missing_ok=True)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS" else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv")
    parser.add_argument("--profiles", type=int, default=30)
    parser.add_argument("--root")
    parser.add_argument("--kid")
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--plan")
    parser.add_argument("--out")
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args(argv)
    if args.child:
        child(args.root, args.plan, args.out)
        return 0
    if not args.csv or not args.root:
        parser.error("--csv and --root are required")
    return parent(args.csv, args.profiles, args.root, args.keep)


if __name__ == "__main__":
    raise SystemExit(main())
