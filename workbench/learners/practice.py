"""Synthetic practice learner model used by persistent populations and demos.

This is an explicitly synthetic, deterministic finite-state model. It is not a
model of a child, a validated instructional-effect estimator, or human data.
The model carries a small amount of latent state (target mastery, transfer
mastery, durability), advances on an integer virtual clock, and produces
deterministic item-level responses from a hash-based counter stream so paired
branches and restarts reproduce exactly.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from typing import Any

MODEL_VERSION = "iel-synthetic-practice-v1"
STATE_SCHEMA = "iel.synthetic.learner.state.v1"
SKILLS = ("target", "transfer")

# Defaults are fixed here and copied into every population manifest. Changing
# them changes the model fingerprint and is rejected when opening old stores.
DEFAULT_MODEL_CONFIG: dict[str, Any] = {
    "model_version": MODEL_VERSION,
    "initial_target": [0.18, 0.52],
    "initial_transfer": [0.12, 0.36],
    "durability_floor": 0.10,
    "practice_gain_per_item": {"massed": 0.140, "spaced": 0.060},
    "durability_gain_per_item": {"massed": 0.025, "spaced": 0.100},
    "transfer_gain_per_item": {"massed": 0.012, "spaced": 0.018},
    "forgetting_rate": 0.16,
    "durability_protection": 0.85,
    "response_floor": 0.12,
    "response_slope": 0.78,
    "items_per_test": 8,
}


class ModelConfigError(ValueError):
    pass


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def validate_model_config(config: dict[str, Any]) -> dict[str, Any]:
    """Validate and return a deep copy of a model configuration."""
    if not isinstance(config, dict):
        raise ModelConfigError("model config must be an object")
    cfg = copy.deepcopy(DEFAULT_MODEL_CONFIG)
    cfg.update(config)
    if cfg.get("model_version") != MODEL_VERSION:
        raise ModelConfigError(f"unsupported model_version: {cfg.get('model_version')!r}")
    for key in ("initial_target", "initial_transfer"):
        pair = cfg.get(key)
        if (not isinstance(pair, list) or len(pair) != 2
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in pair)
                or not 0.0 <= pair[0] < pair[1] <= 1.0):
            raise ModelConfigError(f"{key} must be an increasing pair in [0, 1]")
    for key in ("durability_floor", "forgetting_rate", "durability_protection",
                "response_floor", "response_slope"):
        value = cfg.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ModelConfigError(f"{key} must be a non-negative finite number")
    if cfg["response_floor"] + cfg["response_slope"] > 1.0 + 1e-12:
        raise ModelConfigError("response floor + slope must not exceed 1")
    if cfg["durability_protection"] > 1.0:
        raise ModelConfigError("durability_protection must be in [0, 1]")
    for key in ("practice_gain_per_item", "durability_gain_per_item", "transfer_gain_per_item"):
        gains = cfg.get(key)
        if not isinstance(gains, dict) or set(gains) != {"massed", "spaced"}:
            raise ModelConfigError(f"{key} must define massed and spaced")
        for mode, value in gains.items():
            if type(value) not in (int, float) or not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ModelConfigError(f"{key}.{mode} must be in [0, 1]")
    items = cfg.get("items_per_test")
    if type(items) is not int or not 1 <= items <= 1000:
        raise ModelConfigError("items_per_test must be an integer in [1, 1000]")
    return cfg


def model_fingerprint(config: dict[str, Any]) -> str:
    return sha256_json(validate_model_config(config))


def _uniform(seed: Any, *parts: Any) -> float:
    """Deterministic U(0,1) from SHA-256; independent of Python's RNG version."""
    payload = "|".join([str(seed), *[str(part) for part in parts]]).encode("utf-8")
    word = int.from_bytes(hashlib.sha256(payload).digest()[:8], "big")
    return (word + 0.5) / float(1 << 64)


def initial_state(seed: int, config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Deterministically initialize one synthetic learner at virtual tick 0."""
    cfg = validate_model_config(config or {})
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    lo_t, hi_t = cfg["initial_target"]
    lo_x, hi_x = cfg["initial_transfer"]
    m_target = lo_t + (hi_t - lo_t) * _uniform(seed, "initial-target")
    m_transfer = lo_x + (hi_x - lo_x) * _uniform(seed, "initial-transfer")
    return {
        "schema_version": STATE_SCHEMA,
        "model_version": cfg["model_version"],
        "learner_seed": seed,
        "virtual_time": 0,
        "mastery": {"target": m_target, "transfer": m_transfer},
        "durability": float(cfg["durability_floor"]),
        "practice": {"target_items": 0, "sessions": 0},
        "cost": {"practice_items": 0, "active_ticks": 0},
        "assessments": 0,
    }


def validate_state(state: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = validate_model_config(config or {})
    if not isinstance(state, dict) or state.get("schema_version") != STATE_SCHEMA:
        raise ValueError("unsupported learner state schema")
    if state.get("model_version") != cfg["model_version"]:
        raise ValueError("learner state model_version differs from population model")
    if type(state.get("virtual_time")) is not int or state["virtual_time"] < 0:
        raise ValueError("virtual_time must be a non-negative integer")
    mastery = state.get("mastery")
    if not isinstance(mastery, dict) or set(mastery) != set(SKILLS):
        raise ValueError("mastery must contain target and transfer")
    for key in SKILLS:
        value = mastery[key]
        if type(value) not in (int, float) or not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError(f"mastery.{key} must be in [0, 1]")
    d = state.get("durability")
    if type(d) not in (int, float) or not math.isfinite(d) or not 0.0 <= d <= 1.0:
        raise ValueError("durability must be in [0, 1]")
    return copy.deepcopy(state)


def advance(state: dict[str, Any], ticks: int, config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Advance virtual time; mastery decays with durability-protected forgetting."""
    if type(ticks) is not int or ticks < 0:
        raise ValueError("ticks must be a non-negative integer")
    cfg = validate_model_config(config or {})
    out = validate_state(state, cfg)
    if ticks == 0:
        return out
    protection = 1.0 - cfg["durability_protection"] * out["durability"]
    factor = math.exp(-cfg["forgetting_rate"] * ticks * protection)
    out["mastery"] = {skill: out["mastery"][skill] * factor for skill in SKILLS}
    out["virtual_time"] += ticks
    return out


def practice(state: dict[str, Any], items: int, mode: str,
             config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Apply a practice session on the target skill.

    ``mode`` is ``massed`` or ``spaced``. Transfer mastery receives a smaller
    gain per item. Durability increases per item and differs by mode.
    """
    if type(items) is not int or items < 0:
        raise ValueError("items must be a non-negative integer")
    if mode not in ("massed", "spaced"):
        raise ValueError("mode must be massed or spaced")
    cfg = validate_model_config(config or {})
    out = validate_state(state, cfg)
    if items == 0:
        return out
    lr = cfg["practice_gain_per_item"][mode]
    dg = cfg["durability_gain_per_item"][mode]
    tg = cfg["transfer_gain_per_item"][mode]
    for _ in range(items):
        out["mastery"]["target"] += (1.0 - out["mastery"]["target"]) * lr
        out["mastery"]["transfer"] += (1.0 - out["mastery"]["transfer"]) * tg
        out["durability"] += (1.0 - out["durability"]) * dg
    out["practice"]["target_items"] += items
    out["practice"]["sessions"] += 1
    out["cost"]["practice_items"] += items
    out["cost"]["active_ticks"] += 1
    return out


def response_probability(state: dict[str, Any], skill: str,
                         config: dict[str, Any] | None = None) -> float:
    cfg = validate_model_config(config or {})
    st = validate_state(state, cfg)
    if skill not in SKILLS:
        raise ValueError(f"unknown skill: {skill}")
    p = cfg["response_floor"] + cfg["response_slope"] * st["mastery"][skill]
    return min(1.0, max(0.0, p))


def expected_score(state: dict[str, Any], skill: str,
                   config: dict[str, Any] | None = None) -> float:
    """Expected proportion correct over a test, without response sampling."""
    return response_probability(state, skill, config)


def assess(state: dict[str, Any], skill: str, items: int | None = None,
           config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Draw a deterministic item-level test score at the current virtual time.

    The counter stream is keyed by learner seed, skill and tick, so paired
    branches share draws (common random numbers) without consuming model state.
    """
    cfg = validate_model_config(config or {})
    st = validate_state(state, cfg)
    if skill not in SKILLS:
        raise ValueError(f"unknown skill: {skill}")
    n = cfg["items_per_test"] if items is None else items
    if type(n) is not int or not 1 <= n <= 1000:
        raise ValueError("items must be an integer in [1, 1000]")
    p = response_probability(st, skill, cfg)
    draws = [_uniform(st["learner_seed"], "response", skill, st["virtual_time"], i) < p
             for i in range(n)]
    correct = sum(1 for value in draws if value)
    return {
        "skill": skill,
        "tick": st["virtual_time"],
        "items": n,
        "correct": correct,
        "score": correct / n,
        "expected_score": p,
        "response_probability": p,
        "item_draws": draws,
    }


def apply_event(state: dict[str, Any], event: dict[str, Any],
                config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Apply one serializable event to a learner state, returning a new state."""
    cfg = validate_model_config(config or {})
    if not isinstance(event, dict) or "type" not in event:
        raise ValueError("event must be an object with a type")
    kind = event["type"]
    if kind == "advance":
        return advance(state, event.get("ticks"), cfg)
    if kind == "practice":
        return practice(state, event.get("items"), event.get("mode"), cfg)
    raise ValueError(f"unknown event type: {kind!r}")
