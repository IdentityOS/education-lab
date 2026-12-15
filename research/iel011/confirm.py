"""IEL-011 confirmation run.

Refuses to execute unless docs/research/IEL-011-PROTOCOL.md matches the
committed digest in PROTOCOL.sha256. Development data are never mixed in.
"""
from __future__ import annotations

import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np
import scipy

import core as c
import runner
import scenarios

REPS = 300
HERE = Path(__file__).resolve().parent
PROTOCOL = HERE.parent.parent / "docs" / "research" / "IEL-011-PROTOCOL.md"
DIGEST_FILE = HERE / "PROTOCOL.sha256"
BOOT = 2000
BOOT_SEED = 991011


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_digest() -> str:
    if not PROTOCOL.exists() or not DIGEST_FILE.exists():
        raise SystemExit("protocol or digest missing; refusing to run")
    actual = sha256(PROTOCOL)
    expected = DIGEST_FILE.read_text().strip().split()[0]
    if actual != expected:
        raise SystemExit(
            f"protocol digest mismatch: {actual} != {expected}; refusing to run"
        )
    return actual


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (float(centre - half), float(centre + half))


def mean(rows, method, key):
    return float(np.mean([r["methods"][method][key] for r in rows]))


def boot_savings(rows, guarded, other, seed=BOOT_SEED, B=BOOT):
    rng = np.random.default_rng(seed)
    g = np.array([r["methods"][guarded]["learners"] for r in rows])
    o = np.array([r["methods"][other]["learners"] for r in rows])
    idx = rng.integers(0, len(rows), (B, len(rows)))
    ratio = 1 - g[idx].mean(1) / o[idx].mean(1)
    return [float(np.quantile(ratio, 0.025)), float(np.quantile(ratio, 0.975))]


def boot_diff(rows, a, b, key, seed=BOOT_SEED, B=BOOT):
    rng = np.random.default_rng(seed)
    x = np.array([r["methods"][a][key] for r in rows])
    y = np.array([r["methods"][b][key] for r in rows])
    idx = rng.integers(0, len(rows), (B, len(rows)))
    d = (x - y)[idx].mean(1)
    return [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))]


def run_group(worlds, bank, seed_base, methods):
    rows = []
    for i, world in enumerate(worlds):
        res = runner.run_scenario(
            world, bank, methods, REPS, seed_base + i, **scenarios.guard_parameters()
        )
        rows.append(
            dict(
                name=world.name or f"{bank}{i}",
                bank=bank,
                effect=c.world_effect(world),
                methods=res,
            )
        )
    return rows


def main():
    digest = check_digest()
    start = time.monotonic()
    methods = c.METHODS

    in_bank = []
    for bank in ("M", "N"):
        in_bank += run_group(scenarios.confirmation_in_bank()[bank], bank, 50000 if bank == "M" else 60000, methods)

    miss = run_group(scenarios.misspecified_worlds(), "M", 70000, methods)
    small = run_group(scenarios.small_effect_worlds(), "M", 80000, methods)

    pairs, _, _ = c.certificate_pairs(c.BANK_D)
    cert_worlds = []
    for a, b in pairs:
        cert_worlds.append(c.World(T=c.BANK_D[a].T, r=c.BANK_D[a].r, s=c.BANK_D[a].s,
                                   prior=c.BANK_D[a].prior,
                                   name=f"cert-{a}-{b}"))
    cert = run_group(cert_worlds, "D", 85000, methods)

    in_elig = [r for r in in_bank if abs(r["effect"]) >= 0.05]
    miss_elig = [r for r in miss if abs(r["effect"]) >= 0.05]
    groups = dict(
        in_bank_all=in_bank,
        in_bank_eligible=in_elig,
        misspecified_eligible=miss_elig,
        small_effect=small,
        certificate=cert,
    )

    # Aggregate summaries per group and bank.
    agg = {}
    for gname, rows in groups.items():
        agg[gname] = {
            m: {k: mean(rows, m, k) for k in ("correct", "wrong", "abstain", "learners", "practice", "delayed", "veto_rate")}
            for m in methods
        }
    for bank in ("M", "N"):
        rows = [r for r in in_elig if r["bank"] == bank]
        agg[f"in_bank_eligible_{bank}"] = {
            m: {k: mean(rows, m, k) for k in ("correct", "wrong", "abstain", "learners")}
            for m in methods
        }

    # --- Gates -------------------------------------------------------------
    g1_pooled = agg["in_bank_eligible"]["guarded"]["correct"]
    g1_M = agg["in_bank_eligible_M"]["guarded"]["correct"]
    g1_N = agg["in_bank_eligible_N"]["guarded"]["correct"]
    G1 = bool(g1_pooled >= 0.95 and g1_M >= 0.95 and g1_N >= 0.95)

    g2_wrong = agg["misspecified_eligible"]["guarded"]["wrong"]
    d_wrong = agg["misspecified_eligible"]["direct"]["wrong"]
    g2_per_world = [r["methods"]["guarded"]["wrong"] for r in miss_elig]
    # Finite-simulation uncertainty for the mean over these fixed worlds.
    # Each world's rate is binomial with REPS draws, so var(mean) is the sum of
    # p(1-p)/REPS divided by the squared number of worlds. This is not a
    # superpopulation interval; the between-world range is reported separately.
    g2_mc_se = float(
        np.sqrt(sum(p * (1 - p) for p in g2_per_world) / REPS) / len(g2_per_world)
    )
    G2 = bool(g2_wrong <= 0.05 and g2_wrong <= d_wrong + 0.01)

    # G3: cheapest comparator that is itself accurate and safe.
    candidates = []
    for m in methods:
        if m == "guarded":
            continue
        if (
            agg["in_bank_eligible"][m]["correct"] >= 0.95
            and agg["misspecified_eligible"][m]["wrong"] <= 0.05
        ):
            candidates.append(m)
    best = min(candidates, key=lambda m: agg["in_bank_eligible"][m]["learners"]) if candidates else None
    savings = (
        1 - agg["in_bank_eligible"]["guarded"]["learners"] / agg["in_bank_eligible"][best]["learners"]
        if best
        else None
    )
    G3 = bool(best is not None and savings >= 0.25)
    savings_ci = boot_savings(in_elig, "guarded", best) if best else None

    G4 = bool(agg["certificate"]["guarded"]["wrong"] <= 0.05)
    G5 = bool(agg["in_bank_eligible"]["guarded"]["abstain"] <= 0.10)

    # Historical secondary comparisons on the original 25% rule.
    hist = {}
    for m in ("eig", "sign_mi"):
        s = 1 - agg["in_bank_eligible"]["guarded"]["learners"] / agg["in_bank_eligible"][m]["learners"]
        hist[m] = dict(savings=s, passes_25=s >= 0.25, ci=boot_savings(in_elig, "guarded", m))

    # Per-scenario pass/fail detail.
    per_world = [
        dict(group=gname, name=r["name"], effect=r["effect"],
             methods={m: r["methods"][m] for m in methods})
        for gname, rows in groups.items() for r in rows
    ]

    gates = dict(
        G1_accuracy=G1,
        G1_detail=dict(pooled=g1_pooled, bank_M=g1_M, bank_N=g1_N, threshold=0.95),
        G2_safety=G2,
        G2_detail=dict(
            guarded_wrong=g2_wrong,
            direct_wrong=d_wrong,
            threshold=0.05,
            per_world_wrong=g2_per_world,
            world_range=[float(min(g2_per_world)), float(max(g2_per_world))],
            mc_interval_95=[g2_wrong - 1.96 * g2_mc_se, g2_wrong + 1.96 * g2_mc_se],
            legacy_wilson_on_world_mean=wilson(
                round(g2_wrong * len(miss_elig)), len(miss_elig)
            ),
            interval_note=(
                "mc_interval_95 is finite-simulation uncertainty for the mean "
                "over these seven fixed worlds. The between-world range is "
                "reported separately. legacy_wilson_on_world_mean is retained "
                "for provenance and is not a superpopulation interval."
            ),
        ),
        G3_efficiency_under_safety=G3,
        G3_detail=dict(best_safe_comparator=best, candidates=candidates,
                       savings=savings, savings_ci=savings_ci, threshold=0.25),
        G4_nonidentification=G4,
        G4_detail=dict(guarded_wrong=agg["certificate"]["guarded"]["wrong"]),
        G5_abstention=G5,
        G5_detail=dict(guarded_abstain=agg["in_bank_eligible"]["guarded"]["abstain"], threshold=0.10),
        historical=hist,
    )

    out = dict(
        protocol_digest=digest,
        reps=REPS,
        versions=dict(
            python=platform.python_version(),
            numpy=np.__version__,
            scipy=scipy.__version__,
        ),
        source_sha256=dict(
            core=sha256(HERE / "core.py"),
            scenarios=sha256(HERE / "scenarios.py"),
            runner=sha256(HERE / "runner.py"),
            confirm=sha256(HERE / "confirm.py"),
        ),
        aggregates=agg,
        gates=gates,
        per_world=per_world,
        elapsed=time.monotonic() - start,
    )
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    print(json.dumps(gates, indent=2))
    print("elapsed", round(out["elapsed"], 1))


if __name__ == "__main__":
    main()
