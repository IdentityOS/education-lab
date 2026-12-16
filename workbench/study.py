"""Outcome-blind paired submissions stored as native IdentityOS snapshots."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import jsonschema
from runtime.persistence import JSONFileBackend
from validation_package import score

ROOT = Path(score.__file__).parent
IDENTITY = "iel-study-v1"


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def read(path):
    obj = json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)
    digest(obj)  # Reject nonfinite values, including exponent overflow.
    return obj


def methods():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
            (Path(__file__), Path(score.__file__), ROOT / "input.schema.json",
             ROOT / "predictions.schema.json")}


def freeze(store, tasks, candidate, baseline, threshold, protocol, independent=False):
    if type(threshold) not in (int, float) or not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("positive finite threshold required")
    if not protocol.strip():
        raise ValueError("empty protocol")
    jsonschema.validate(tasks, read(ROOT / "input.schema.json"))
    ids = {t["task_id"] for t in tasks}
    if len(ids) != len(tasks) or any(not i.strip() for i in ids):
        raise ValueError("invalid or duplicate task ID")
    for task in tasks:
        for key in ("arm_a", "arm_b", "contrast", "primary_outcome", "outcome_timing"):
            if not task.get(key, "").strip():
                raise ValueError("missing task field " + key)
    for rows in (candidate, baseline):
        jsonschema.validate(rows, read(ROOT / "predictions.schema.json"))
        if len(rows) != len(tasks) or {r["task_id"] for r in rows} != ids:
            raise ValueError("require one submission per task")
        for row in rows:
            if "probabilities" not in row:
                raise ValueError("explicit probabilities required, including abstentions")
            score.normalise_probabilities(row["probabilities"])
    data = dict(version=1, independent_experiments=independent, tasks=tasks, candidate=candidate, baseline=baseline,
                threshold=threshold, protocol=protocol, methods=methods())
    Path(store).mkdir(mode=0o700, parents=True, exist_ok=False)
    db = JSONFileBackend(root_dir=str(store))
    sid = db.save_snapshot(IDENTITY, data)
    receipt = digest([IDENTITY, sid, data])
    if restore(store, receipt) != data:
        raise ValueError("snapshot round trip failed")
    return receipt


def restore(store, receipt):
    if not Path(store).is_dir():
        raise ValueError("missing study")
    db = JSONFileBackend(root_dir=str(store))
    env = db.load(IDENTITY, "latest") or {}
    sid = env.get("snapshot_id")
    data = env.get("data")
    if not sid or env.get("identity_id") != IDENTITY or digest([IDENTITY, sid, data]) != receipt:
        raise ValueError("study does not match external receipt")
    if db.load(IDENTITY, "snapshot:" + sid) != env or data["methods"] != methods():
        raise ValueError("snapshot or scoring code changed")
    return data


def paired(candidate, baseline, independent):
    """One equally weighted accuracy difference per task, including abstentions."""
    diffs = [int(a["correct"]) - int(b["correct"])
             for a, b in zip(candidate, baseline, strict=True)]
    n = len(diffs)
    wins, losses = diffs.count(1), diffs.count(-1)
    result = dict(candidate_only_correct=wins, baseline_only_correct=losses,
                  ties=n-wins-losses, accuracy_difference=(wins-losses)/n,
                  independent_experiments_asserted=independent)
    for key, rows in (("candidate", candidate), ("baseline", baseline)):
        material = [r for r in rows if r["material"]]
        wrong = sum((r["truth"], r["prediction"]) in
                    (("positive", "negative"), ("negative", "positive")) for r in material)
        decided = sum(not r["abstain"] for r in material)
        result[key] = dict(wrong_sign=wrong, material=len(material), decided_material=decided,
                           wrong_per_material=wrong/len(material) if material else None,
                           wrong_per_decided_material=wrong/decided if decided else None)
    if independent:
        import numpy as np
        import scipy
        from scipy.stats import binomtest
        from scipy.stats import beta

        # Counts resampled from the empirical distribution of paired differences.
        seed, draws = 20261216, 20000
        counts = np.random.default_rng(seed).multinomial(
            n, [wins/n, losses/n, (n-wins-losses)/n], size=draws)
        boot = (counts[:, 0] - counts[:, 1]) / n
        result.update(numpy=np.__version__, scipy=scipy.__version__, seed=seed, draws=draws,
                      exact_mcnemar_two_sided=binomtest(wins, wins+losses).pvalue if wins+losses else 1.,
                      paired_percentile_95=np.quantile(boot, [.025, .975]).tolist()
                      if len(set(diffs)) > 1 else None)
        for key in ("candidate", "baseline"):
            stats = result[key]
            k, m = stats["wrong_sign"], stats["material"]
            stats["wrong_per_material_clopper_pearson_95"] = [
                float(beta.ppf(.025, k, m-k+1)) if k else 0.,
                float(beta.ppf(.975, k+1, m-k)) if k < m else 1.
            ] if m else None
    return result


def evaluate(store, receipt, outcomes):
    study = restore(store, receipt)
    truth = read(outcomes)
    threshold = truth["materiality_threshold_pp"]
    if type(threshold) not in (float, int) or threshold != study["threshold"]:
        raise ValueError("threshold changed after freeze")
    if any(type(v) not in (int, float) or abs(v) > 100 for v in truth["effects"].values()):
        raise ValueError("expected percentage point differences in [-100,100]")
    reports = {k: score.score(study["tasks"], truth, study[k]) for k in ("candidate", "baseline")}
    differences = [a["brier"] - b["brier"] for a, b in
                   zip(reports["candidate"]["rows"], reports["baseline"]["rows"], strict=True)]
    return dict(receipt=receipt, outcomes_sha256=digest(truth),
                evidence="custody and sampling assumptions unverified",
                paired_accuracy=paired(reports["candidate"]["rows"], reports["baseline"]["rows"],
                                       study["independent_experiments"]),
                synthetic_declared=any(t.get("synthetic_example") for t in study["tasks"]),
                mean_paired_brier_candidate_minus_baseline=math.fsum(differences)/len(differences),
                **reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="action")
    make = sub.add_parser("freeze")
    for name in ("store", "tasks", "candidate", "baseline", "protocol"):
        make.add_argument("--" + name, required=True, type=Path)
    make.add_argument("--threshold", type=float, required=True)
    make.add_argument("--independent-experiments", action="store_true",
                      help="assert independent sampling and one task per experiment before outcomes")
    check = sub.add_parser("score")
    for name in ("store", "receipt", "outcomes"):
        check.add_argument("--" + name, required=True)
    args = parser.parse_args()
    try:
        if args.action == "freeze":
            print(freeze(args.store, read(args.tasks), read(args.candidate), read(args.baseline),
                         args.threshold, args.protocol.read_text(encoding="utf8"), args.independent_experiments))
        else:
            print(json.dumps(evaluate(args.store, args.receipt, args.outcomes), indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, jsonschema.ValidationError) as exc:
        print("Study rejected:", type(exc).__name__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
