"""Post-hoc aggregate-only diagnostics for ETRIALS-RETRO-1; no raw student data."""
from pathlib import Path
from collections import defaultdict
import itertools
import json
import random

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "workbench/human/results/etrials-retro-1"

def load():
    rows = json.loads((ART / "per_contrast.json").read_text())["contrasts"]
    pred = json.loads((ART / "predictions.json").read_text())
    return rows, pred

def key(row):
    return row["experiment_id"], row["pair"]

def correct(row):
    return int(bool(row["sign_correct"]) and not bool(row["abstain"]))

def audit(rows, preds, threshold=.02, draws=20000, seed=20261216):
    test = {key(r): r for r in rows if r["split"] == "test"}
    if not test:
        raise ValueError("empty test set")
    material = {k for k, r in test.items() if abs(r["effect"]) >= threshold}
    if not material:
        raise ValueError("empty material set")
    models = {}
    for name, values in preds.items():
        indexed = {key(r): r for r in values}
        if len(indexed) != len(values) or set(indexed) != set(test):
            raise ValueError("duplicate or mismatched prediction keys")
        if any(abs(indexed[k]["truth"] - test[k]["effect"]) > 1e-6 for k in test):
            raise ValueError("prediction truth mismatch")
        pos = [indexed[k] for k in material if test[k]["effect"] > 0]
        neg = [indexed[k] for k in material if test[k]["effect"] < 0]
        cp, cn = sum(map(correct, pos)), sum(map(correct, neg))
        models[name] = {"positive": [cp, len(pos)], "negative": [cn, len(neg)],
                        "balanced_accuracy": (cp/len(pos)+cn/len(neg))/2 if pos and neg else None,
                        "accuracy": (cp+cn)/len(material),
                        "mae": sum(abs(r["prediction"]-r["truth"]) for r in values)/len(values)}
    ridge = {key(r):r for r in preds["ridge_metadata"]}
    base = {key(r):r for r in preds["pair_label_mean"]}
    groups = defaultdict(lambda: [0,0,0])
    for k in sorted(material):
        g = groups[k[0]]
        g[0] += 1
        g[1] += correct(ridge[k])
        g[2] += correct(base[k])
    gs = list(groups.values())
    deltas = [g[1]-g[2] for g in gs]
    observed = sum(deltas)
    if len(gs) > 20:
        raise ValueError("exact sign-flip enumeration limited to 20 clusters")
    p = sum(abs(sum(s*d for s,d in zip(signs,deltas))) >= abs(observed)
            for signs in itertools.product((-1,1), repeat=len(gs))) / 2**len(gs)
    rng = random.Random(seed)
    r_boot, d_boot = [], []
    for _ in range(draws):
        sample = [rng.choice(gs) for _ in gs]
        n = sum(g[0] for g in sample)
        r = sum(g[1] for g in sample)
        b = sum(g[2] for g in sample)
        r_boot.append(r/n)
        d_boot.append((r-b)/n)
    def interval(v):
        v.sort()
        return [v[int(.025*len(v))],v[int(.975*len(v))-1]]
    resolved = [k for k in material if test[k]["ci_low"]>0 or test[k]["ci_high"]<0]
    return {"classification":"post-hoc class A aggregate audit; not confirmation",
            "test_contrasts":len(test),"material_contrasts":len(material),
            "material_experiments":len(gs),"models":models,
            "constant_positive_diagnostic":sum(test[k]["effect"]>0 for k in material)/len(material),
            "zero_effect_mae":sum(abs(r["effect"]) for r in test.values())/len(test),
            "sign_resolved":len(resolved),"ridge_correct_sign_resolved":sum(correct(ridge[k]) for k in resolved),
            "paired_cluster_sign_flip_p":p,"ridge_cluster_bootstrap_95":interval(r_boot),
            "paired_difference_cluster_bootstrap_95":interval(d_boot),
            "bootstrap":{"draws":draws,"seed":seed,"unit":"experiment; contrast weighted"}}

if __name__ == "__main__":
    print(json.dumps(audit(*load()), indent=2, sort_keys=True, allow_nan=False))
