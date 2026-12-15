#!/usr/bin/env python3
"""Independent scorer for IEL instructional-decision validation.

This file is deliberately standalone. It imports only the Python standard
library and does **not** import any IdentityOS research code, so an external
validator can read, audit and run it without trusting the benchmark.

It scores predictions made *before* outcomes were released. The custodian keeps
``outcomes.json``; the validator sees only ``task.json`` and emits
``predictions.json``.

Truth is derived from the recorded effect and a materiality threshold, never
from a hand-labelled answer key:

    effect >=  threshold  -> "positive"
    effect <= -threshold  -> "negative"
    otherwise             -> "no_material_difference"

Usage:
    python score.py --tasks task.json --outcomes outcomes.json \
        --predictions predictions.json [--out report.json] \
        [--allow-missing-as-abstain]

Exit codes: 0 scored, 2 invalid input.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter

CLASSES = ("positive", "negative", "no_material_difference")
DECISIONS = CLASSES + ("abstain",)
UNIFORM = {c: 1.0 / len(CLASSES) for c in CLASSES}


def _load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _fail(msg):
    print("invalid input: " + msg, file=sys.stderr)
    raise SystemExit(2)


def derive_truth(effect, threshold):
    if not isinstance(effect, (int, float)) or not math.isfinite(effect):
        _fail("effect must be a finite number")
    if (not isinstance(threshold, (int, float)) or not math.isfinite(threshold)
            or threshold <= 0):
        _fail("materiality threshold must be a finite positive number")
    if effect >= threshold:
        return "positive"
    if effect <= -threshold:
        return "negative"
    return "no_material_difference"


def normalise_probabilities(raw):
    if raw is None:
        return dict(UNIFORM)
    if not isinstance(raw, dict):
        _fail("probabilities must be an object")
    if set(raw) != set(CLASSES):
        _fail("probabilities must have exactly the keys " + ", ".join(CLASSES))
    vals = {}
    for c in CLASSES:
        v = raw[c]
        if not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 or v > 1:
            _fail("probability for %s must be in [0, 1]" % c)
        vals[c] = float(v)
    total = sum(vals.values())
    if abs(total - 1.0) > 1e-6:
        _fail("probabilities must sum to 1 (got %.6f)" % total)
    return vals


def brier(probs, truth):
    return sum((probs[c] - (1.0 if c == truth else 0.0)) ** 2 for c in CLASSES)


def score(tasks, outcomes, predictions, allow_missing_as_abstain=False):
    if not isinstance(tasks, list) or not tasks:
        _fail("tasks must be a non-empty list")
    task_ids = [t.get("task_id") for t in tasks]
    if len(set(task_ids)) != len(task_ids):
        _fail("duplicate task_id in tasks")
    if not isinstance(outcomes, dict):
        _fail("outcomes must be an object keyed by task_id")
    if not isinstance(predictions, list):
        _fail("predictions must be a list")

    by_id = {}
    for p in predictions:
        tid = p.get("task_id")
        if tid in by_id:
            _fail("duplicate prediction for task_id %r" % tid)
        by_id[tid] = p

    threshold = outcomes.get("materiality_threshold_pp")
    if (not isinstance(threshold, (int, float))
            or not math.isfinite(threshold) or threshold <= 0):
        _fail("outcomes must contain a finite positive materiality_threshold_pp")
    effects = outcomes.get("effects")
    if not isinstance(effects, dict):
        _fail("outcomes must contain an effects object keyed by task_id")

    task_meta = {t["task_id"]: t for t in tasks}
    missing_outcome = [tid for tid in task_ids if tid not in effects]
    if missing_outcome:
        _fail("no outcome for task(s): " + ", ".join(map(str, missing_outcome)))
    extra = set(effects) - set(task_ids)
    if extra:
        _fail("outcome(s) for unknown task(s): " + ", ".join(sorted(map(str, extra))))

    missing_pred = [tid for tid in task_ids if tid not in by_id]
    if missing_pred and not allow_missing_as_abstain:
        _fail("no prediction for task(s): " + ", ".join(map(str, missing_pred)))

    rows = []
    for tid in task_ids:
        truth = derive_truth(float(effects[tid]), float(threshold))
        p = by_id.get(tid, {"prediction": "abstain"})
        pred = p.get("prediction", "abstain")
        if pred not in DECISIONS:
            _fail("prediction for %r must be one of %s" % (tid, ", ".join(DECISIONS)))
        probs = normalise_probabilities(p.get("probabilities"))
        correct = pred == truth
        rows.append(
            dict(
                task_id=tid,
                truth=truth,
                prediction=pred,
                correct=bool(correct),
                abstain=pred == "abstain",
                material=truth != "no_material_difference",
                brier=brier(probs, truth),
                probabilities=probs,
            )
        )

    n = len(rows)
    abstained = sum(r["abstain"] for r in rows)
    decided = n - abstained
    correct = sum(r["correct"] for r in rows)
    material = [r for r in rows if r["material"]]
    nulls = [r for r in rows if not r["material"]]
    material_correct = sum(r["correct"] for r in material)
    null_correct = sum(r["correct"] for r in nulls)
    decided_rows = [r for r in rows if not r["abstain"]]

    confusion = {t: Counter() for t in CLASSES}
    for r in rows:
        confusion[r["truth"]][r["prediction"]] += 1

    return dict(
        n_tasks=n,
        n_material=len(material),
        n_null=len(nulls),
        decided=decided,
        abstained=abstained,
        accuracy_all=correct / n,
        accuracy_decided=(sum(r["correct"] for r in decided_rows) / decided) if decided else None,
        abstention_rate=abstained / n,
        sign_accuracy_material=(material_correct / len(material)) if material else None,
        null_accuracy=(null_correct / len(nulls)) if nulls else None,
        mean_brier=sum(r["brier"] for r in rows) / n,
        confusion={t: dict(c) for t, c in confusion.items()},
        materiality_threshold_pp=float(threshold),
        rows=rows,
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--outcomes", required=True)
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--out")
    ap.add_argument("--allow-missing-as-abstain", action="store_true")
    args = ap.parse_args(argv)

    report = score(
        _load(args.tasks),
        _load(args.outcomes),
        _load(args.predictions),
        allow_missing_as_abstain=args.allow_missing_as_abstain,
    )
    text = json.dumps(report, indent=2, sort_keys=True, allow_nan=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
