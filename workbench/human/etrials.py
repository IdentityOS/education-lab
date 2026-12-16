"""Retrospective E-TRIALS human-data benchmark.

This module deliberately uses only public aggregate fields from the ASSISTments
E-TRIALS archive. It never writes student-level rows to its output. The protocol
is frozen in `protocol.json`; the benchmark is evidence class A (retrospective),
not prospective validation.
"""
from __future__ import annotations

import csv
import hashlib
import math
import random
import re
from collections import defaultdict
from pathlib import Path

from ..util import package_versions, sha256_file, write_json

HERE = Path(__file__).resolve().parent
DEFAULT_PROTOCOL = HERE / "protocol.json"
STOPWORDS = {"vs", "and", "or", "the", "a", "an", "to", "with", "without", "for", "of", "in", "on", "by"}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify_data(data_dir: Path, protocol: dict) -> dict:
    found = {}
    for name, meta in protocol["data"]["files"].items():
        path = data_dir / name
        if not path.exists():
            raise FileNotFoundError(f"missing required E-TRIALS file: {path}")
        actual = sha256_file(path)
        if actual != meta["sha256"]:
            raise ValueError(f"hash mismatch for {name}: {actual} != {meta['sha256']}")
        found[name] = {"sha256": actual, "bytes": path.stat().st_size}
    return found


def load_categories(path: Path) -> dict[str, str]:
    categories = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            eid = row.get("Experiment ID", "").strip()
            if eid and eid not in categories:
                categories[eid] = row.get("Research Question Category", "").strip() or "unknown"
    return categories


def _variance(values, mean):
    return sum((x - mean) ** 2 for x in values) / (len(values) - 1) if len(values) > 1 else 0.0


def load_contrasts(path: Path, categories: dict[str, str], min_per_arm: int = 50):
    """Aggregate the archive into unique experiment-by-contrast effects."""
    grouped = defaultdict(list)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            eid = row["experiment_id"].strip()
            pair = row["independent_measure_pair"].strip()
            outcome = row["normalized_student_learning"]
            if outcome == "":
                continue
            grouped[(eid, pair)].append(
                (
                    row["student_id"].strip(),
                    row["condition"].strip(),
                    float(outcome),
                    row.get("assignment_completed", "").strip(),
                )
            )

    seen = set()
    contrasts = []
    for (eid, pair), rows in sorted(grouped.items()):
        fingerprint = _sha("\n".join(sorted(f"{s}|{c}|{v}" for s, c, v, _ in rows)))
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        arms = defaultdict(list)
        completed = defaultdict(list)
        for _, condition, value, done in rows:
            arms[condition].append(value)
            completed[condition].append(done == "1")
        if set(arms) != {"0", "1"}:
            continue
        if len(arms["0"]) < min_per_arm or len(arms["1"]) < min_per_arm:
            continue
        m0 = sum(arms["0"]) / len(arms["0"])
        m1 = sum(arms["1"]) / len(arms["1"])
        v0 = _variance(arms["0"], m0)
        v1 = _variance(arms["1"], m1)
        se = math.sqrt(v0 / len(arms["0"]) + v1 / len(arms["1"]))
        effect = m1 - m0
        contrasts.append(
            {
                "experiment_id": eid,
                "pair": pair,
                "category": categories.get(eid, "unknown"),
                "n0": len(arms["0"]),
                "n1": len(arms["1"]),
                "mean0": m0,
                "mean1": m1,
                "effect": effect,
                "se": se,
                "ci_low": effect - 1.96 * se,
                "ci_high": effect + 1.96 * se,
                "completed0": sum(completed["0"]) / len(completed["0"]),
                "completed1": sum(completed["1"]) / len(completed["1"]),
                "fingerprint": fingerprint,
            }
        )
    return contrasts


def split_contrasts(contrasts, seed: str, train_experiments: int):
    experiments = sorted({c["experiment_id"] for c in contrasts}, key=lambda e: _sha(f"{seed}|{e}"))
    train = set(experiments[:train_experiments])
    test = set(experiments[train_experiments:])
    return {
        "seed": seed,
        "train_experiments": sorted(train),
        "test_experiments": sorted(test),
        "train": [c for c in contrasts if c["experiment_id"] in train],
        "test": [c for c in contrasts if c["experiment_id"] in test],
    }


def _mean(values):
    return sum(values) / len(values)


def _bootstrap_ci(values, rng, n=2000):
    if not values:
        return [0.0, 0.0]
    draws = []
    for _ in range(n):
        draws.append(_mean([values[rng.randrange(len(values))] for _ in values]))
    draws.sort()
    return [draws[int(0.025 * n)], draws[int(0.975 * n) - 1]]


def _wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [centre - half, centre + half]


def _token_features(text: str):
    tokens = [t for t in re.split(r"[^a-z0-9]+", text.lower()) if t and t not in STOPWORDS]
    return sorted(set(tokens))


def _design_matrix(contrasts, categories, tokens, category_vocab):
    rows = []
    for c in contrasts:
        row = [1.0, math.log(c["n0"] + c["n1"])]
        row.extend(1.0 if categories.get(c["experiment_id"]) == cat else 0.0 for cat in category_vocab)
        row.extend(1.0 if tok in _token_features(c["pair"]) else 0.0 for tok in tokens)
        rows.append(row)
    return rows


def _solve(matrix, target, penalty=1.0):
    try:
        import numpy as np
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("ridge_metadata requires numpy") from exc
    X = np.asarray(matrix, dtype=float)
    y = np.asarray(target, dtype=float)
    p = X.shape[1]
    reg = np.eye(p) * penalty
    reg[0, 0] = 0.0  # do not penalise the intercept
    beta = np.linalg.solve(X.T @ X + reg, X.T @ y)
    return beta


def fit_methods(train, test, rng):
    global_mean = _mean([c["effect"] for c in train])
    global_ci = _bootstrap_ci([c["effect"] for c in train], rng)
    majority = 1 if sum(c["effect"] > 0 for c in train) >= sum(c["effect"] < 0 for c in train) else -1
    majority_effect = majority * _mean([abs(c["effect"]) for c in train])

    by_label = defaultdict(list)
    for c in train:
        by_label[c["pair"]].append(c["effect"])
    label_mean = {k: _mean(v) for k, v in by_label.items()}
    label_ci = {k: _bootstrap_ci(v, rng, n=500) for k, v in by_label.items()}

    # Empirical-Bayes shrinkage on exact contrast labels.
    label_vars = {}
    for k, vals in by_label.items():
        group = [c for c in train if c["pair"] == k]
        label_vars[k] = _mean([c["se"] ** 2 for c in group])
    if len(label_mean) > 1:
        between = _variance(list(label_mean.values()), _mean(list(label_mean.values())))
        within = _mean(list(label_vars.values()))
        tau2 = max(0.0, between - within)
    else:
        tau2, within = 0.0, 0.0

    categories = {c["experiment_id"]: c["category"] for c in train + test}
    category_vocab = sorted({c["category"] for c in train})
    tokens = sorted({t for c in train for t in _token_features(c["pair"])})
    X_train = _design_matrix(train, categories, tokens, category_vocab)
    X_test = _design_matrix(test, categories, tokens, category_vocab)
    beta = _solve(X_train, [c["effect"] for c in train])
    ridge_train_pred = [sum(b * x for b, x in zip(beta, row)) for row in X_train]
    ridge_resid = [c["effect"] - p for c, p in zip(train, ridge_train_pred)]
    ridge_sd = math.sqrt(_mean([r * r for r in ridge_resid])) if ridge_resid else 0.0

    methods = {}
    for method in ("majority_sign", "global_mean", "pair_label_mean", "pair_label_shrink", "ridge_metadata"):
        preds = []
        for c in test:
            if method == "majority_sign":
                pred, lo, hi = majority_effect, None, None
            elif method == "global_mean":
                pred, lo, hi = global_mean, global_ci[0], global_ci[1]
            elif method == "pair_label_mean":
                pred = label_mean.get(c["pair"], global_mean)
                lo, hi = label_ci.get(c["pair"], global_ci)
            elif method == "pair_label_shrink":
                if c["pair"] in label_mean:
                    w = tau2 / (tau2 + label_vars[c["pair"]]) if (tau2 + label_vars[c["pair"]]) > 0 else 0.0
                    pred = w * label_mean[c["pair"]] + (1 - w) * global_mean
                else:
                    pred = global_mean
                lo, hi = pred - 1.96 * max(ridge_sd, c["se"]), pred + 1.96 * max(ridge_sd, c["se"])
            else:
                row = _design_matrix([c], categories, tokens, category_vocab)[0]
                pred = sum(b * x for b, x in zip(beta, row))
                lo, hi = pred - 1.96 * ridge_sd, pred + 1.96 * ridge_sd
            preds.append(
                {
                    "experiment_id": c["experiment_id"],
                    "pair": c["pair"],
                    "truth": c["effect"],
                    "prediction": pred,
                    "ci_low": lo,
                    "ci_high": hi,
                    "abstain": abs(pred) < 0.02,
                    "sign_correct": (pred > 0 and c["effect"] > 0) or (pred < 0 and c["effect"] < 0),
                }
            )
        methods[method] = preds
    return methods, {"global_mean": global_mean, "global_ci": global_ci, "majority_sign": majority,
                     "tau2": tau2, "ridge_sd": ridge_sd, "n_tokens": len(tokens)}


def metrics(predictions, threshold=0.02):
    material = [p for p in predictions if abs(p["truth"]) >= threshold]
    all_rows = predictions
    decided = [p for p in all_rows if not p["abstain"]]
    correct_material = sum(1 for p in material if p["sign_correct"] and not p["abstain"])
    correct_all = sum(1 for p in all_rows if p["sign_correct"] and not p["abstain"])
    correct_decided = sum(1 for p in decided if p["sign_correct"])
    coverage = [p for p in all_rows if p["ci_low"] is not None and p["ci_low"] <= p["truth"] <= p["ci_high"]]
    mae = _mean([abs(p["prediction"] - p["truth"]) for p in all_rows])
    rmse = math.sqrt(_mean([(p["prediction"] - p["truth"]) ** 2 for p in all_rows]))
    return {
        "n_test": len(all_rows),
        "n_material": len(material),
        "sign_accuracy_material": correct_material / len(material) if material else None,
        "sign_accuracy_material_wilson": _wilson(correct_material, len(material)) if material else None,
        "sign_accuracy_all": correct_all / len(all_rows) if all_rows else None,
        "sign_accuracy_decided": correct_decided / len(decided) if decided else None,
        "abstention_rate": 1 - len(decided) / len(all_rows) if all_rows else None,
        "mae_effect": mae,
        "rmse_effect": rmse,
        "interval_coverage_95": len(coverage) / len(all_rows) if all_rows else None,
        "calibration_slope": _slope([p["prediction"] for p in all_rows], [p["truth"] for p in all_rows]),
    }


def _slope(xs, ys):
    if len(xs) < 2:
        return None
    mx, my = _mean(xs), _mean(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom if denom else None


def _cluster_bootstrap_mae(predictions, rng, n=1000):
    by_exp = defaultdict(list)
    for p in predictions:
        by_exp[p["experiment_id"]].append(abs(p["prediction"] - p["truth"]))
    groups = list(by_exp.values())
    draws = []
    for _ in range(n):
        sample = []
        for _ in groups:
            sample.extend(groups[rng.randrange(len(groups))])
        draws.append(_mean(sample))
    draws.sort()
    return [draws[int(0.025 * n)], draws[int(0.975 * n) - 1]]


def run_benchmark(data_dir: Path | str, out_dir: Path | str, protocol_path: Path | str = DEFAULT_PROTOCOL):
    data_dir, out_dir = Path(data_dir), Path(out_dir)
    protocol = __import__("json").loads(Path(protocol_path).read_text(encoding="utf-8"))
    hashes = verify_data(data_dir, protocol)
    categories = load_categories(data_dir / "experiment_descriptions.csv")
    contrasts = load_contrasts(
        data_dir / "processed_experiment_data.csv",
        categories,
        protocol["eligibility"]["min_students_per_arm"],
    )
    split = split_contrasts(
        contrasts,
        protocol["split"]["seed"],
        protocol["split"]["train_experiments"],
    )
    rng = random.Random(protocol["split"]["seed"])
    methods, fit_info = fit_methods(split["train"], split["test"], rng)
    results = {
        "benchmark_id": protocol["benchmark_id"],
        "evidence_class": "A",
        "claim_scope": protocol["claim_scope"],
        "protocol_sha256": sha256_file(Path(protocol_path)),
        "dataset": {
            "name": protocol["data"]["source"],
            "osf": protocol["data"]["osf"],
            "doi": protocol["data"]["doi"],
            "license_terms": protocol["data"]["license_terms"],
        },
        "data_hashes": hashes,
        "n_contrasts": len(contrasts),
        "n_experiments": len({c["experiment_id"] for c in contrasts}),
        "split": {k: v for k, v in split.items() if k not in ("train", "test")},
        "n_train_contrasts": len(split["train"]),
        "n_test_contrasts": len(split["test"]),
        "fit_info": fit_info,
        "methods": {},
        "threshold_sensitivity": {},
        "limitations": [
            "Retrospective public archive; outcomes have been public since 2021.",
            "The analyst inspected aggregate effects during feasibility before freezing the protocol.",
            "Statistical baselines do not memorize records, but the design is class A, not prospective.",
            "Some experiments contribute multiple contrasts; the split is by experiment, but contrasts within an experiment are not independent.",
            "Normalized student learning is used as distributed; the analysis does not re-derive or validate it.",
            "No causal identification beyond the original randomized experiments; no classroom or transportability claim.",
        ],
        "environment": package_versions(),
    }
    for name, preds in methods.items():
        results["methods"][name] = metrics(preds)
        results["methods"][name]["mae_cluster_bootstrap_95"] = _cluster_bootstrap_mae(preds, rng)
        for threshold in (0.01, 0.02, 0.05):
            results["threshold_sensitivity"].setdefault(str(threshold), {})[name] = metrics(preds, threshold)["sign_accuracy_material"]

    baselines = ("majority_sign", "global_mean", "pair_label_mean", "pair_label_shrink")
    best_baseline = max(baselines, key=lambda m: results["methods"][m]["sign_accuracy_material"] or 0.0)
    best_point = results["methods"][best_baseline]["sign_accuracy_material"]
    clearing = []
    for name, m in results["methods"].items():
        lower = (m["sign_accuracy_material_wilson"] or [0.0, 0.0])[0]
        m["clears_prespecified_rule"] = bool(lower > best_point)
        if name not in baselines and m["clears_prespecified_rule"]:
            clearing.append(name)
    results["decision"] = {
        "rule": protocol["metrics"]["success_rule"],
        "best_baseline": best_baseline,
        "best_baseline_point": best_point,
        "methods_clearing_rule": clearing,
        "note": "Post-hoc reading of a prespecified rule on one small test set. It is not external validation and does not establish transportability.",
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "results.json", results)
    with open(out_dir / "per_contrast.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["experiment_id", "pair", "category", "n0", "n1", "effect", "se", "split"])
        for c in contrasts:
            writer.writerow([c["experiment_id"], c["pair"], c["category"], c["n0"], c["n1"],
                             f"{c['effect']:.6f}", f"{c['se']:.6f}",
                             "train" if c in split["train"] else "test"])
    def _native(value):
        if isinstance(value, bool):
            return bool(value)
        if isinstance(value, int):
            return int(value)
        if isinstance(value, float) or hasattr(value, "item"):
            return round(float(value), 6)
        return value

    write_json(out_dir / "per_contrast.json", {
        "experiments": {c["experiment_id"]: c["category"] for c in contrasts},
        "contrasts": [
            {key: _native(c[key])
             for key in ("experiment_id", "pair", "category", "n0", "n1", "effect", "se",
                         "ci_low", "ci_high", "completed0", "completed1")}
            | {"split": "train" if c in split["train"] else "test"}
            for c in contrasts
        ],
    })
    write_json(out_dir / "predictions.json", {
        method: [
            {key: _native(p[key])
             for key in ("experiment_id", "pair", "truth", "prediction", "ci_low", "ci_high",
                         "abstain", "sign_correct")}
            for p in preds
        ]
        for method, preds in methods.items()
    })
    with open(out_dir / "predictions.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["method", "experiment_id", "pair", "truth", "prediction",
                         "ci_low", "ci_high", "abstain", "sign_correct"])
        for method, preds in methods.items():
            for p in preds:
                writer.writerow([method, p["experiment_id"], p["pair"], f"{p['truth']:.6f}",
                                 f"{p['prediction']:.6f}",
                                 "" if p["ci_low"] is None else f"{p['ci_low']:.6f}",
                                 "" if p["ci_high"] is None else f"{p['ci_high']:.6f}",
                                 int(p["abstain"]), int(p["sign_correct"])])
    (out_dir / "report.md").write_text(_report(results), encoding="utf-8")
    return results


def _report(results):
    lines = [
        "# E-TRIALS retrospective human benchmark",
        "",
        "**Evidence class A — retrospective human-data benchmarking. Not prospective validation.**",
        "",
        results["claim_scope"],
        "",
        f"- Unique contrasts: {results['n_contrasts']} across {results['n_experiments']} experiments",
        f"- Train/test: {results['n_train_contrasts']}/{results['n_test_contrasts']} contrasts; experiments held out whole",
        f"- Protocol SHA-256: `{results['protocol_sha256']}`",
        f"- Dataset: {results['dataset']['name']} ({results['dataset']['osf']}, {results['dataset']['doi']})",
        f"- License: {results['dataset']['license_terms']}",
        "",
        "## Decision under the prespecified rule",
        "",
        f"Best baseline `{results['decision']['best_baseline']}`: "
        f"{results['decision']['best_baseline_point']:.3f} material sign accuracy. "
        "Methods whose material-accuracy Wilson lower bound exceeds that point estimate: "
        + (", ".join(f"`{m}`" for m in results["decision"]["methods_clearing_rule"]) or "none")
        + ".",
        "",
        results["decision"]["note"],
        "",
        "## Results",
        "",
        "| Method | Material sign accuracy | 95% Wilson | MAE | RMSE | 95% coverage | Abstention |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    for name, m in results["methods"].items():
        acc = m["sign_accuracy_material"]
        ci = m["sign_accuracy_material_wilson"]
        lines.append(
            f"| {name} | {acc:.3f} | [{ci[0]:.3f}, {ci[1]:.3f}] | {m['mae_effect']:.3f} | "
            f"{m['rmse_effect']:.3f} | {m['interval_coverage_95']:.3f} | {m['abstention_rate']:.3f} |"
        )
    lines += [
        "",
        "## Threshold sensitivity",
        "",
        "| Threshold | " + " | ".join(results["methods"]) + " |",
        "|---|" + "---|" * len(results["methods"]),
    ]
    for threshold, values in results["threshold_sensitivity"].items():
        lines.append("| " + threshold + " | " + " | ".join(f"{values[m]:.3f}" for m in results["methods"]) + " |")
    lines += [
        "",
        "## Limitations",
        "",
    ] + [f"- {x}" for x in results["limitations"]] + [
        "",
        "No raw student records are included in this report or its artifacts.",
    ]
    return "\n".join(lines) + "\n"
