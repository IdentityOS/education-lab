"""Synthetic A/B/C practice demonstration for the IEL research platform demo.

Three conditions are applied to paired synthetic learners by forking the same
persistent IdentityOS learner snapshot:

* A — massed practice (8 items on the target skill at tick 0)
* B — spaced practice (2 items at each of ticks 0, 1, 2, 3)
* C — no extra practice control (virtual time passes)

Outcomes are immediate target posttest (tick 4), delayed target posttest
(tick 12), delayed transfer posttest (tick 12), and practice-item cost (8, 8,
0). This is a known-truth synthetic pipeline demonstration, not human evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

from ..learners import practice
from ..native import MissingNativeSDK
from ..population import Population
from ..util import package_versions, sha256_file, write_json

HERE = Path(__file__).resolve().parent
DEFAULT_PROTOCOL = HERE / "abc_practice" / "protocol.json"
DEFAULT_DEV_OUT = HERE / "abc_practice" / "dev-results.json"
DEFAULT_CONFIRM_OUT = HERE / "abc_practice" / "confirmation-results.json"
ARMS = ("A", "B", "C")
ARM_LABEL = {"A": "massed practice", "B": "spaced practice", "C": "no-practice control"}
OUTCOMES = ("immediate_target", "delayed_target", "delayed_transfer")
CONTRASTS = (("B", "A"), ("B", "C"), ("A", "C"))

# These constants are part of the frozen analysis code. Any change after the
# protocol is frozen changes the file hash and the confirmation run refuses.
ANALYSIS_DEFAULTS = {
    "bootstrap_draws": 2000,
    "bootstrap_seed": 20261216,
    "naive_item_bootstrap_draws": 1000,
    "naive_item_bootstrap_seed": 20261217,
    "confidence": 0.95,
}


def contrast_key(arm_a: str, arm_b: str) -> str:
    return f"{arm_a}-{arm_b}"


def _mean(values: list[float]) -> float:
    return math.fsum(values) / len(values)


def _sd(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    m = _mean(values)
    return math.sqrt(math.fsum((v - m) ** 2 for v in values) / (len(values) - 1))


def _percentile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        raise ValueError("empty sample")
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = (len(sorted_values) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_values[lo]
    frac = pos - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def _paired_bootstrap_ci(values: list[float], draws: int, seed: int) -> list[float]:
    rng = random.Random(seed)
    n = len(values)
    means = []
    for _ in range(draws):
        total = 0.0
        for _ in range(n):
            total += values[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    return [_percentile(means, 0.025), _percentile(means, 0.975)]


def _independent_item_bootstrap_ci(items_a: list[int], items_b: list[int],
                                   draws: int, seed: int) -> list[float]:
    """Misspecified bootstrap treating every repeated item response as independent.

    It ignores both the paired learner structure and the repeated-item clustering
    within a learner. This is the naive analysis diagnostic, not the primary CI.
    """
    rng = random.Random(seed)
    na, nb = len(items_a), len(items_b)
    means = []
    for _ in range(draws):
        sa = sum(items_a[rng.randrange(na)] for _ in range(na)) / na
        sb = sum(items_b[rng.randrange(nb)] for _ in range(nb)) / nb
        means.append(sa - sb)
    means.sort()
    return [_percentile(means, 0.025), _percentile(means, 0.975)]


def _schedule(arm: str) -> list[dict[str, Any]]:
    if arm == "A":
        return [
            {"type": "practice", "items": 8, "mode": "massed"},
            {"type": "advance", "ticks": 4},
        ]
    if arm == "B":
        events: list[dict[str, Any]] = []
        for _ in range(4):
            events.append({"type": "practice", "items": 2, "mode": "spaced"})
            events.append({"type": "advance", "ticks": 1})
        return events
    if arm == "C":
        return [{"type": "advance", "ticks": 4}]
    raise ValueError(f"unknown arm: {arm}")


def simulate_population(store: Path | str, population_id: str,
                        seeds: list[int], model_config: dict[str, Any], *,
                        progress=None, expected_native_commit: str | None = None) -> list[dict[str, Any]]:
    """Run the three-arm synthetic schedule using native persistent learners.

    Returns per-base-seed observed scores, item draws, expected scores and
    costs. The snapshots remain in *store* for inspection/recovery.
    """
    cfg = practice.validate_model_config(model_config)
    items = cfg["items_per_test"]
    pop = Population.initialize(store, population_id, seeds=seeds, config=cfg)
    base_ids = pop.learner_ids()
    rows: list[dict[str, Any]] = []
    with pop.batch():
        for base_index, base in enumerate(base_ids):
            base_state = pop.state(base)
            base_seed = base_state["learner_seed"]
            branches = {arm: pop.fork(base, f"arm_{arm}") for arm in ARMS}
            arm_rows: dict[str, dict[str, Any]] = {}
            for arm in ARMS:
                branch_id = branches[arm]["learner_id"]
                result4 = pop.apply_many(branch_id, _schedule(arm))
                state4 = result4["state"]
                if state4["virtual_time"] != 4:
                    raise AssertionError("schedule did not reach tick 4")
                imm = practice.assess(state4, "target", items, cfg)
                exp_imm = practice.expected_score(state4, "target", cfg)
                result12 = pop.apply_many(branch_id, [{"type": "advance", "ticks": 8}])
                state12 = result12["state"]
                if state12["virtual_time"] != 12:
                    raise AssertionError("schedule did not reach tick 12")
                delayed = practice.assess(state12, "target", items, cfg)
                transfer = practice.assess(state12, "transfer", items, cfg)
                exp_delayed = practice.expected_score(state12, "target", cfg)
                exp_transfer = practice.expected_score(state12, "transfer", cfg)
                arm_rows[arm] = {
                    "scores": {
                        "immediate_target": imm["score"],
                        "delayed_target": delayed["score"],
                        "delayed_transfer": transfer["score"],
                    },
                    "expected": {
                        "immediate_target": exp_imm,
                        "delayed_target": exp_delayed,
                        "delayed_transfer": exp_transfer,
                    },
                    "items": {
                        "immediate_target": [int(v) for v in imm["item_draws"]],
                        "delayed_target": [int(v) for v in delayed["item_draws"]],
                        "delayed_transfer": [int(v) for v in transfer["item_draws"]],
                    },
                    "cost": {
                        "practice_items": state12["cost"]["practice_items"],
                        "active_ticks": state12["cost"]["active_ticks"],
                    },
                    "snapshot_id": result12["snapshot_id"],
                    "state_sha256": result12["state_sha256"],
                }
            rows.append({
                "seed": base_seed,
                "base_learner_id": base,
                "branches": {arm: branches[arm]["learner_id"] for arm in ARMS},
                "arms": arm_rows,
            })
            if progress is not None:
                progress({"stage": "simulate", "completed": base_index + 1,
                          "total": len(base_ids),
                          "message": f"simulated paired synthetic seed {base_seed}"})
    # Reopen from native snapshots to verify the persisted trajectory matches.
    reopened = Population.open(store, population_id)
    info = reopened.inspect()
    if info["learners_count"] != 4 * len(seeds):
        raise AssertionError("unexpected persisted population size")
    if expected_native_commit is not None:
        actual_commit = info.get("native", {}).get("pinned_commit")
        if actual_commit != expected_native_commit:
            raise ValueError(
                f"native SDK pin mismatch: protocol {expected_native_commit} != runtime {actual_commit}"
            )
    return rows


def analyze(rows: list[dict[str, Any]], *, model_config: dict[str, Any],
            analysis: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute paired estimates, bootstrap intervals and misspecification checks."""
    cfg = practice.validate_model_config(model_config)
    params = dict(ANALYSIS_DEFAULTS)
    if analysis:
        params.update(analysis)
    draws = int(params["bootstrap_draws"])
    seed = int(params["bootstrap_seed"])
    naive_draws = int(params["naive_item_bootstrap_draws"])
    naive_seed = int(params["naive_item_bootstrap_seed"])
    n = len(rows)
    if n < 2:
        raise ValueError("at least two paired seeds are required")

    # Arm-level observed and expected means.
    arm_means: dict[str, dict[str, Any]] = {}
    for arm in ARMS:
        arm_means[arm] = {}
        for outcome in OUTCOMES:
            observed = [r["arms"][arm]["scores"][outcome] for r in rows]
            expected = [r["arms"][arm]["expected"][outcome] for r in rows]
            arm_means[arm][outcome] = {
                "observed_mean": _mean(observed),
                "observed_sd": _sd(observed),
                "expected_mean": _mean(expected),
            }
        items = [r["arms"][arm]["cost"]["practice_items"] for r in rows]
        ticks = [r["arms"][arm]["cost"]["active_ticks"] for r in rows]
        arm_means[arm]["cost"] = {
            "practice_items_mean": _mean(items),
            "practice_items_values": sorted(set(items)),
            "active_ticks_mean": _mean(ticks),
        }

    # Contrast-level paired analysis.
    paired: dict[str, dict[str, Any]] = {}
    naive: dict[str, dict[str, Any]] = {}
    for arm_a, arm_b in CONTRASTS:
        key = contrast_key(arm_a, arm_b)
        paired[key] = {"arm_a": arm_a, "arm_b": arm_b, "outcomes": {}}
        naive[key] = {"arm_a": arm_a, "arm_b": arm_b, "outcomes": {}}
        for outcome in OUTCOMES:
            observed_diffs = [
                r["arms"][arm_a]["scores"][outcome] - r["arms"][arm_b]["scores"][outcome]
                for r in rows
            ]
            expected_diffs = [
                r["arms"][arm_a]["expected"][outcome] - r["arms"][arm_b]["expected"][outcome]
                for r in rows
            ]
            ci = _paired_bootstrap_ci(observed_diffs, draws, seed)
            truth = _mean(expected_diffs)
            estimate = _mean(observed_diffs)
            paired[key]["outcomes"][outcome] = {
                "n_paired_learners": n,
                "observed_mean_difference": estimate,
                "paired_sd": _sd(observed_diffs),
                "known_truth_expected_difference": truth,
                "absolute_error_vs_truth": abs(estimate - truth),
                "signed_error_vs_truth": estimate - truth,
                "bootstrap_95_ci": ci,
                "ci_width": ci[1] - ci[0],
                "ci_includes_truth": ci[0] <= truth <= ci[1],
            }
            items_a = [int(bit) for r in rows for bit in r["arms"][arm_a]["items"][outcome]]
            items_b = [int(bit) for r in rows for bit in r["arms"][arm_b]["items"][outcome]]
            naive_ci = _independent_item_bootstrap_ci(items_a, items_b, naive_draws, naive_seed)
            naive[key]["outcomes"][outcome] = {
                "n_items_arm_a": len(items_a),
                "n_items_arm_b": len(items_b),
                "n_paired_learners": n,
                "independent_item_bootstrap_95_ci": naive_ci,
                "ci_width": naive_ci[1] - naive_ci[0],
                "width_ratio_vs_paired_learner_ci": (
                    (naive_ci[1] - naive_ci[0]) / paired[key]["outcomes"][outcome]["ci_width"]
                    if paired[key]["outcomes"][outcome]["ci_width"] > 0 else None
                ),
                "ci_includes_truth": naive_ci[0] <= truth <= naive_ci[1],
            }

    # Misspecified effect-transfer models.
    immediate_equals_delayed = {}
    transfer_equals_delayed = {}
    for arm_a, arm_b in CONTRASTS:
        key = contrast_key(arm_a, arm_b)
        imm_effect = paired[key]["outcomes"]["immediate_target"]["observed_mean_difference"]
        del_truth = paired[key]["outcomes"]["delayed_target"]["known_truth_expected_difference"]
        tr_truth = paired[key]["outcomes"]["delayed_transfer"]["known_truth_expected_difference"]
        immediate_equals_delayed[key] = {
            "predicted_delayed_effect": imm_effect,
            "known_truth_delayed_effect": del_truth,
            "absolute_error": abs(imm_effect - del_truth),
        }
        transfer_equals_delayed[key] = {
            "predicted_transfer_effect": paired[key]["outcomes"]["delayed_target"]["observed_mean_difference"],
            "known_truth_transfer_effect": tr_truth,
            "absolute_error": abs(
                paired[key]["outcomes"]["delayed_target"]["observed_mean_difference"] - tr_truth
            ),
        }

    # Cost and naive decision selectors.
    best_by_outcome = {}
    for outcome in OUTCOMES:
        winner = max(ARMS, key=lambda a: arm_means[a][outcome]["observed_mean"])
        best_by_outcome[outcome] = {
            "selected_arm": winner,
            "observed_mean": arm_means[winner][outcome]["observed_mean"],
            "cost_items": arm_means[winner]["cost"]["practice_items_mean"],
        }
    delayed_gain_over_control = {
        arm: paired[contrast_key(arm, "C")]["outcomes"]["delayed_target"]["observed_mean_difference"]
        for arm in ("A", "B")
    }
    cost_summary = {
        "unit": "practice items",
        "practice_items_by_arm": {
            arm: arm_means[arm]["cost"]["practice_items_mean"] for arm in ARMS
        },
        "active_ticks_by_arm": {
            arm: arm_means[arm]["cost"]["active_ticks_mean"] for arm in ARMS
        },
        "added_practice_items_vs_control": {
            arm: arm_means[arm]["cost"]["practice_items_mean"]
            - arm_means["C"]["cost"]["practice_items_mean"]
            for arm in ARMS
        },
        "delayed_gain_over_control": delayed_gain_over_control,
        "delayed_gain_per_added_item": {
            arm: (delayed_gain_over_control[arm] / arm_means[arm]["cost"]["practice_items_mean"])
            if arm_means[arm]["cost"]["practice_items_mean"] > 0 else None
            for arm in ("A", "B")
        },
    }

    return {
        "study_id": "SYNTH-ABC-1",
        "evidence_class": "synthetic known-truth platform demonstration",
        "not_human_validation": True,
        "arms": {arm: ARM_LABEL[arm] for arm in ARMS},
        "outcomes": list(OUTCOMES),
        "n_paired_seeds": n,
        "model_version": cfg["model_version"],
        "model_config": cfg,
        "model_fingerprint": practice.model_fingerprint(cfg),
        "analysis_parameters": {
            "bootstrap_draws": draws,
            "bootstrap_seed": seed,
            "naive_item_bootstrap_draws": naive_draws,
            "naive_item_bootstrap_seed": naive_seed,
            "confidence": 0.95,
            "unit_of_analysis": "paired synthetic learner (one base seed; repeated item responses nested)",
        },
        "arm_means": arm_means,
        "paired_contrasts": paired,
        "naive_item_pseudoreplication": naive,
        "misspecified_models": {
            "immediate_equals_delayed": {
                "description": "Predicts delayed effects equal immediate effects; ignores forgetting.",
                "contrasts": immediate_equals_delayed,
            },
            "transfer_equals_delayed": {
                "description": "Predicts transfer effects equal delayed target effects; ignores transfer limits.",
                "contrasts": transfer_equals_delayed,
            },
            "independent_item_pseudoreplication": {
                "description": "Treats every repeated item response in each arm as independent; ignores learner pairing and clustering.",
                "contrasts": naive,
            },
        },
        "cost": cost_summary,
        "best_observed_arm_by_outcome": best_by_outcome,
        "per_seed_scores": [
            {"seed": r["seed"], "arms": {arm: r["arms"][arm]["scores"] for arm in ARMS}}
            for r in rows
        ],
    }


def evaluate_gates(result: dict[str, Any], gates: dict[str, Any]) -> dict[str, Any]:
    """Evaluate prespecified gates against a result object and protocol gates."""
    checks: dict[str, Any] = {}
    paired = result["paired_contrasts"]

    # G1: known-truth recovery tolerance for each prespecified contrast/outcome.
    g1 = gates["G1_truth_tolerance_pp"]
    tol = g1["tolerance_pp"] / 100.0
    outcome = g1["outcome"]
    detail = {}
    for key in g1["contrasts"]:
        err = paired[key]["outcomes"][outcome]["absolute_error_vs_truth"]
        detail[key] = {"absolute_error": err, "tolerance": tol, "passed": err <= tol}
    checks["G1_truth_tolerance"] = {
        "passed": all(v["passed"] for v in detail.values()),
        "threshold_pp": g1["tolerance_pp"],
        "outcome": outcome,
        "contrasts": detail,
    }

    # G2: primary delayed contrast CI excludes zero.
    g2 = gates["G2_primary_ci"]
    key, outcome = g2["contrast"], g2["outcome"]
    ci = paired[key]["outcomes"][outcome]["bootstrap_95_ci"]
    checks["G2_primary_ci_lower_gt_zero"] = {
        "passed": ci[0] > g2["lower_bound"],
        "contrast": key,
        "outcome": outcome,
        "ci": ci,
        "lower_bound": g2["lower_bound"],
    }

    # G3: expected immediate/delayed sign crossover in a named contrast.
    g3 = gates["G3_immediate_delayed_crossover"]
    key = g3["contrast"]
    imm_eff = paired[key]["outcomes"]["immediate_target"]["observed_mean_difference"]
    del_eff = paired[key]["outcomes"]["delayed_target"]["observed_mean_difference"]
    checks["G3_immediate_delayed_crossover"] = {
        "passed": ((imm_eff < 0) if g3["immediate_sign"] == "negative" else (imm_eff > 0))
                  and ((del_eff > 0) if g3["delayed_sign"] == "positive" else (del_eff < 0)),
        "contrast": key,
        "immediate_difference": imm_eff,
        "delayed_difference": del_eff,
        "expected_immediate_sign": g3["immediate_sign"],
        "expected_delayed_sign": g3["delayed_sign"],
    }

    # G4: cost accounting exactly matches the declared schedule.
    g4 = gates["G4_cost_exact"]
    actual_items = {arm: result["cost"]["practice_items_by_arm"][arm] for arm in ARMS}
    actual_ticks = {arm: result["cost"]["active_ticks_by_arm"][arm] for arm in ARMS}
    item_ok = all(abs(actual_items[arm] - g4["practice_items"][arm]) < 1e-9 for arm in ARMS)
    tick_ok = all(abs(actual_ticks[arm] - g4["active_ticks"][arm]) < 1e-9 for arm in ARMS)
    checks["G4_cost_exact"] = {
        "passed": bool(item_ok and tick_ok),
        "expected_practice_items": g4["practice_items"],
        "observed_practice_items": actual_items,
        "expected_active_ticks": g4["active_ticks"],
        "observed_active_ticks": actual_ticks,
    }

    # G5: misspecification diagnostics fire at declared thresholds.
    g5 = gates["G5_misspecification_detected"]
    naive_ratio = result["naive_item_pseudoreplication"][g5["naive_contrast"]][
        "outcomes"][g5["naive_outcome"]]["width_ratio_vs_paired_learner_ci"]
    naive_detected = naive_ratio is not None and naive_ratio > g5["naive_width_ratio_gt"]
    imm_err = result["misspecified_models"]["immediate_equals_delayed"][
        "contrasts"][g5["immediate_equals_delayed_contrast"]]["absolute_error"]
    imm_detected = imm_err >= g5["immediate_equals_delayed_error_gte"]
    tr_err = result["misspecified_models"]["transfer_equals_delayed"][
        "contrasts"][g5["transfer_equals_delayed_contrast"]]["absolute_error"]
    tr_detected = tr_err >= g5["transfer_equals_delayed_error_gte"]
    checks["G5_misspecification_detected"] = {
        "passed": bool(naive_detected and imm_detected and tr_detected),
        "naive_width_ratio_gt": g5["naive_width_ratio_gt"],
        "naive_width_ratio": naive_ratio,
        "naive_detected": naive_detected,
        "immediate_equals_delayed_error": imm_err,
        "immediate_equals_delayed_error_gte": g5["immediate_equals_delayed_error_gte"],
        "immediate_equals_delayed_detected": imm_detected,
        "transfer_equals_delayed_error": tr_err,
        "transfer_equals_delayed_error_gte": g5["transfer_equals_delayed_error_gte"],
        "transfer_equals_delayed_detected": tr_detected,
    }

    return {"checks": checks, "all_passed": all(c["passed"] for c in checks.values())}


SCIENTIFIC_CODE_FILES = (
    "workbench/learners/practice.py",
    "workbench/native.py",
    "workbench/population.py",
    "workbench/demos/abc_practice.py",
    "workbench/plugins/abc_practice.py",
)


def _code_hashes() -> dict[str, str]:
    repo = Path(__file__).resolve().parents[2]
    return {name: sha256_file(repo / name) for name in SCIENTIFIC_CODE_FILES}


def validate_protocol(protocol: dict[str, Any], *, require_frozen: bool = False) -> dict[str, Any]:
    """Validate the demonstration protocol shape and frozen fields."""
    if not isinstance(protocol, dict):
        raise ValueError("protocol must be an object")
    if protocol.get("schema_version") != "1.0":
        raise ValueError("protocol schema_version must be 1.0")
    if not isinstance(protocol.get("study_id"), str) or not protocol["study_id"].strip():
        raise ValueError("protocol study_id must be a non-empty string")
    if protocol.get("evidence_class") != "synthetic known-truth platform demonstration":
        raise ValueError("protocol evidence_class must declare the synthetic known-truth demonstration")
    if protocol.get("not_human_validation") is not True:
        raise ValueError("protocol must explicitly declare not_human_validation: true")
    populations = protocol.get("populations")
    if not isinstance(populations, dict):
        raise ValueError("protocol populations must be an object")
    seed_sets = {}
    for split in ("development", "confirmation"):
        cfg = populations.get(split)
        if not isinstance(cfg, dict):
            raise ValueError(f"protocol populations.{split} must be an object")
        seed_start, size = cfg.get("seed_start"), cfg.get("size")
        if type(seed_start) is not int or seed_start < 0:
            raise ValueError(f"populations.{split}.seed_start must be a non-negative integer")
        if type(size) is not int or size < 1:
            raise ValueError(f"populations.{split}.size must be a positive integer")
        if size > 5000:
            raise ValueError(f"populations.{split}.size must be <= 5000")
        seeds = set(range(seed_start, seed_start + size))
        seed_sets[split] = seeds
    if seed_sets["development"] & seed_sets["confirmation"]:
        raise ValueError("development and confirmation populations must use disjoint seed ranges")
    cfg = practice.validate_model_config(protocol.get("model_config") or {})
    protocol = dict(protocol)
    protocol["model_config"] = cfg
    analysis = protocol.get("analysis")
    if not isinstance(analysis, dict):
        raise ValueError("protocol analysis must be an object")
    for key in ("bootstrap_draws", "bootstrap_seed",
                "naive_item_bootstrap_draws", "naive_item_bootstrap_seed"):
        if type(analysis.get(key)) is not int:
            raise ValueError(f"analysis.{key} must be an integer")
    if analysis["bootstrap_draws"] < 1 or analysis["naive_item_bootstrap_draws"] < 1:
        raise ValueError("bootstrap draw counts must be positive")
    if analysis.get("confidence") != 0.95:
        raise ValueError("analysis.confidence must be 0.95")
    gates = protocol.get("gates")
    if require_frozen and not isinstance(gates, dict):
        raise ValueError("frozen protocol must define prespecified gates")
    if isinstance(gates, dict):
        for key in ("G1_truth_tolerance_pp", "G2_primary_ci", "G3_immediate_delayed_crossover",
                    "G4_cost_exact", "G5_misspecification_detected"):
            if key not in gates:
                raise ValueError(f"protocol gates missing {key}")
        g1 = gates["G1_truth_tolerance_pp"]
        if (type(g1.get("tolerance_pp")) not in (int, float) or g1["tolerance_pp"] <= 0
                or g1.get("outcome") not in OUTCOMES or not isinstance(g1.get("contrasts"), list)
                or any(c not in ("B-A", "B-C", "A-C") for c in g1["contrasts"])):
            raise ValueError("invalid G1_truth_tolerance_pp gate")
        g2 = gates["G2_primary_ci"]
        if (g2.get("contrast") not in ("B-A", "B-C", "A-C")
                or g2.get("outcome") not in OUTCOMES
                or type(g2.get("lower_bound")) not in (int, float)):
            raise ValueError("invalid G2_primary_ci gate")
        g3 = gates["G3_immediate_delayed_crossover"]
        if (g3.get("contrast") not in ("B-A", "B-C", "A-C")
                or g3.get("immediate_sign") not in ("negative", "positive")
                or g3.get("delayed_sign") not in ("negative", "positive")):
            raise ValueError("invalid G3_immediate_delayed_crossover gate")
        g4 = gates["G4_cost_exact"]
        for field in ("practice_items", "active_ticks"):
            if not isinstance(g4.get(field), dict) or set(g4[field]) != set(ARMS):
                raise ValueError(f"invalid G4_cost_exact.{field}")
        g5 = gates["G5_misspecification_detected"]
        if (g5.get("naive_contrast") not in ("B-A", "B-C", "A-C")
                or g5.get("naive_outcome") not in OUTCOMES
                or type(g5.get("naive_width_ratio_gt")) not in (int, float)
                or type(g5.get("immediate_equals_delayed_error_gte")) not in (int, float)
                or type(g5.get("transfer_equals_delayed_error_gte")) not in (int, float)
                or g5.get("immediate_equals_delayed_contrast") not in ("B-A", "B-C", "A-C")
                or g5.get("transfer_equals_delayed_contrast") not in ("B-A", "B-C", "A-C")):
            raise ValueError("invalid G5_misspecification_detected gate")
    if require_frozen:
        if protocol.get("status") != "frozen_before_confirmation":
            raise ValueError("confirmation requires status frozen_before_confirmation")
        if protocol.get("native_sdk_pinned_commit") != "9e12b149b76a5c1ee57c694e3d5571194f2c56a6":
            raise ValueError("protocol must pin the IdentityOS SDK commit")
        if protocol.get("code_sha256") != _code_hashes():
            raise ValueError("simulator/analysis code changed after protocol freeze")
    return protocol


def _emit(progress, event: dict[str, Any]) -> None:
    if progress is not None:
        progress(event)


def run_split(protocol: dict[str, Any], split: str = "development", *,
              protocol_path: Path | None = None, protocol_sha256_path: Path | None = None,
              store_root: Path | None = None, work_dir: Path | None = None,
              progress=None) -> dict[str, Any]:
    """Run one protocol population split in a temporary/approved native store."""
    if split not in ("development", "confirmation"):
        raise ValueError(f"unknown split: {split}")
    validate_protocol(protocol, require_frozen=(split == "confirmation"))
    if split not in protocol["populations"]:
        raise ValueError(f"protocol has no population for split: {split}")
    pop_cfg = protocol["populations"][split]
    seed_start, size = int(pop_cfg["seed_start"]), int(pop_cfg["size"])
    seeds = [seed_start + i for i in range(size)]
    config = protocol["model_config"]
    analysis = protocol.get("analysis", {})
    cleanup = store_root is None
    if store_root is None:
        store_root = Path(tempfile.mkdtemp(prefix=f"iel-abc-{split}-"))
    store_root = Path(store_root)
    store_root.mkdir(parents=True, exist_ok=True)
    # Deterministic store subdirectory from protocol digest; refuse overwrite.
    digest = practice.sha256_json(protocol)
    store = store_root / f"{protocol['study_id']}-{split}-{digest[:12]}"
    if store.exists():
        raise FileExistsError(f"refusing to overwrite existing population store: {store}")
    _emit(progress, {"stage": "validate", "completed": 1, "total": 1,
                     "message": "validated protocol and population split"})
    if protocol_path is not None:
        if protocol_sha256_path is None:
            protocol_sha256_path = protocol_path.with_name(protocol_path.stem + ".sha256")
        expected = protocol_sha256_path.read_text(encoding="utf-8").split()[0]
        actual = sha256_file(protocol_path)
        if actual != expected:
            raise ValueError("protocol digest does not match frozen protocol.sha256")
        # The digest must match the object actually used.
        if practice.sha256_json(protocol) != practice.sha256_json(
                json.loads(protocol_path.read_text(encoding="utf-8"))):
            raise ValueError("protocol object differs from frozen protocol file")
    if protocol.get("code_sha256") is not None:
        recorded_code = protocol.get("code_sha256")
        current_code = _code_hashes()
        if recorded_code != current_code:
            raise ValueError("simulator/analysis code changed after protocol freeze")
    try:
        rows = simulate_population(
            store, f"{protocol['study_id']}-{split}", seeds, config,
            progress=progress,
            expected_native_commit=protocol.get("native_sdk_pinned_commit"),
        )
        _emit(progress, {"stage": "analyze", "completed": 0, "total": 1,
                         "message": "computing paired contrasts, uncertainty and misspecification diagnostics"})
        result = analyze(rows, model_config=config, analysis=analysis)
        result["split"] = split
        result["result_status"] = (
            "confirmation" if split == "confirmation"
            else "development_exploratory_not_confirmation"
        )
        result["population"] = {
            "seed_start": seed_start,
            "seed_count": size,
            "seeds": seeds,
            "population_id": f"{protocol['study_id']}-{split}",
            "store": str(store),
            "native_sdk_pinned_commit": protocol.get("native_sdk_pinned_commit"),
            "learners_persisted": 4 * size,
        }
        result["protocol_sha256"] = practice.sha256_json(protocol)
        result["protocol_file_sha256"] = sha256_file(protocol_path) if protocol_path else None
        result["code_sha256"] = _code_hashes()
        result["environment"] = package_versions()
        if split == "confirmation" and "gates" in protocol:
            result["gates"] = evaluate_gates(result, protocol["gates"])
        _emit(progress, {"stage": "analyze", "completed": 1, "total": 1,
                         "message": "analysis complete"})
        return result
    finally:
        if cleanup:
            # The persisted native store is temporary for ad-hoc runs. A caller
            # that needs to inspect it supplies store_root/work_dir explicitly.
            shutil.rmtree(store, ignore_errors=True)
            try:
                store_root.rmdir()
            except OSError:
                pass


def default_data_dir() -> Path:
    return Path(os.environ.get("IEL_DATA_DIR") or (Path.home() / ".local" / "share" / "iel-workbench"))


def _build_dev_protocol(model_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Exploratory development settings; thresholds are not confirmation gates."""
    cfg = practice.validate_model_config(model_config or {})
    return {
        "study_id": "SYNTH-ABC-1",
        "schema_version": "1.0",
        "title": "Synthetic massed vs spaced practice platform demonstration",
        "question": "Can the platform persist paired synthetic learners, fork A/B/C interventions and recover known-truth delayed effects with honest uncertainty?",
        "hypothesis": "Massed practice gains immediately, spaced practice retains a delayed advantage, and both cost eight practice items; ignoring forgetting, transfer limits or repeated-item clustering gives misleading analyses.",
        "status": "development_exploration",
        "evidence_class": "synthetic known-truth platform demonstration",
        "not_human_validation": True,
        "model_config": cfg,
        "native_sdk_pinned_commit": "9e12b149b76a5c1ee57c694e3d5571194f2c56a6",
        "populations": {
            "development": {"seed_start": 1100, "size": 80, "purpose": "exploratory development population"},
            "confirmation": {"seed_start": 5000, "size": 160, "purpose": "separate confirmation population; not used for development tuning"},
        },
        "analysis": dict(ANALYSIS_DEFAULTS),
    }


def _load_protocol(path: Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != "1.0":
        raise ValueError("invalid protocol.json")
    return data


def cmd_freeze_protocol(args) -> int:
    """Create the frozen protocol JSON from a prepared draft (before confirmation)."""
    draft = _load_protocol(Path(args.draft))
    if draft.get("status") != "ready_for_freeze":
        print("protocol draft status must be ready_for_freeze", file=sys.stderr)
        return 2
    draft = validate_protocol(draft)
    draft["model_config"] = practice.validate_model_config(draft["model_config"])
    draft["frozen_at"] = getattr(args, "frozen_at", None) or draft.get("frozen_at") or date.today().isoformat()
    draft["status"] = "frozen_before_confirmation"
    draft["native_sdk_pinned_commit"] = "9e12b149b76a5c1ee57c694e3d5571194f2c56a6"
    draft["code_sha256"] = _code_hashes()
    draft = validate_protocol(draft, require_frozen=True)
    out = Path(args.out)
    if out.exists():
        print(f"refusing to overwrite existing protocol file: {out}", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(draft, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    digest = sha256_file(out)
    sha_path = out.with_name(out.stem + ".sha256")
    sha_path.write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    print(json.dumps({"protocol": str(out), "sha256": digest, "sha256_file": str(sha_path)}, indent=2))
    return 0


def cmd_dev(args) -> int:
    protocol = _build_dev_protocol()
    if args.seeds and args.size:
        protocol["populations"]["development"] = {
            "seed_start": args.seed_start, "size": args.size,
            "purpose": "exploratory development population",
        }
    else:
        protocol["populations"]["development"]["size"] = args.size or 80
        protocol["populations"]["development"]["seed_start"] = args.seed_start or 1100
    protocol = validate_protocol(protocol)
    out = Path(args.out) if args.out else default_data_dir() / "abc_practice" / "dev-results.json"
    if out.exists() and not args.force:
        print(f"refusing to overwrite {out}; pass --force for a new exploratory dev run", file=sys.stderr)
        return 2
    store_root = Path(args.store_root) if args.store_root else default_data_dir() / "stores" / "abc-demo-dev"
    result = run_split(protocol, "development", store_root=store_root)
    result["status"] = "development_exploratory_not_confirmation"
    write_json(out, result)
    print(f"wrote exploratory dev results: {out}")
    print(json.dumps({
        "n": result["n_paired_seeds"],
        "delayed": {
            key: {
                "estimate": result["paired_contrasts"][key]["outcomes"]["delayed_target"]["observed_mean_difference"],
                "truth": result["paired_contrasts"][key]["outcomes"]["delayed_target"]["known_truth_expected_difference"],
                "ci": result["paired_contrasts"][key]["outcomes"]["delayed_target"]["bootstrap_95_ci"],
            } for key in ("B-A", "B-C", "A-C")
        },
        "immediate_B-A": result["paired_contrasts"]["B-A"]["outcomes"]["immediate_target"]["observed_mean_difference"],
        "transfer_B-A": result["paired_contrasts"]["B-A"]["outcomes"]["delayed_transfer"]["observed_mean_difference"],
        "naive_width_ratio_B-C_delayed": result["naive_item_pseudoreplication"]["B-C"]["outcomes"]["delayed_target"]["width_ratio_vs_paired_learner_ci"],
        "immediate_equals_delayed_error_B-C": result["misspecified_models"]["immediate_equals_delayed"]["contrasts"]["B-C"]["absolute_error"],
        "transfer_equals_delayed_error_B-C": result["misspecified_models"]["transfer_equals_delayed"]["contrasts"]["B-C"]["absolute_error"],
    }, indent=2, sort_keys=True))
    return 0


def cmd_confirm(args) -> int:
    protocol_path = Path(args.protocol) if args.protocol else DEFAULT_PROTOCOL
    protocol = _load_protocol(protocol_path)
    if protocol.get("status") != "frozen_before_confirmation":
        print("protocol is not marked frozen_before_confirmation", file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else default_data_dir() / "abc_practice" / "confirmation-results.json"
    if out.exists() and not args.force:
        print(f"refusing to overwrite confirmation results: {out}", file=sys.stderr)
        return 2
    store_root = Path(args.store_root) if args.store_root else default_data_dir() / "stores" / "abc-demo-confirm"
    try:
        result = run_split(
            protocol, "confirmation",
            protocol_path=protocol_path,
            protocol_sha256_path=protocol_path.with_name(protocol_path.stem + ".sha256"),
            store_root=store_root,
        )
    except (ValueError, FileExistsError, MissingNativeSDK, OSError) as exc:
        print(f"confirmation refused/blocked: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    write_json(out, result)
    print(f"wrote confirmation results: {out}")
    print(json.dumps({
        "protocol_sha256": result["protocol_sha256"],
        "split": result["split"],
        "n_paired_seeds": result["n_paired_seeds"],
        "gates": {k: v["passed"] for k, v in result["gates"]["checks"].items()},
        "all_gates_passed": result["gates"]["all_passed"],
    }, indent=2, sort_keys=True))
    return 0 if result["gates"]["all_passed"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    dev = sub.add_parser("dev", help="run the exploratory development population")
    dev.add_argument("--seed-start", type=int, default=1100)
    dev.add_argument("--size", type=int, default=80)
    dev.add_argument("--seeds", action="store_true", help="honour seed-start/size explicitly")
    dev.add_argument("--out")
    dev.add_argument("--store-root")
    dev.add_argument("--force", action="store_true")
    dev.set_defaults(func=cmd_dev)

    conf = sub.add_parser("confirm", help="run the frozen confirmation population")
    conf.add_argument("--protocol")
    conf.add_argument("--out")
    conf.add_argument("--store-root")
    conf.add_argument("--force", action="store_true")
    conf.set_defaults(func=cmd_confirm)

    fz = sub.add_parser("freeze-protocol", help="validate a ready draft and write protocol.sha256")
    fz.add_argument("--draft", required=True)
    fz.add_argument("--out", required=True)
    fz.add_argument("--frozen-at", dest="frozen_at")
    fz.set_defaults(func=cmd_freeze_protocol)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError, MissingNativeSDK) as exc:
        print(f"abc practice demo error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
