"""Outcome-free design validation and intervention-support classification.

This module is the boundary between an independent custodian and the IEL
analyst. The custodian exports a design manifest containing only pre-outcome
fields. This validator rejects anything that looks like an outcome, then labels
each contrast as representable or unsupported by the unchanged reference engine.

It does not fit, simulate on, or score any external dataset, and it never reads
the restricted OSF files. Running it is not evidence of blinding; blinding comes
from the custodian separation, of which this is only the file-format half.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

KEYS = ("trial_id", "control", "treatment", "endpoint", "unit")
CONTEXT = ("intervention", "population", "practical_margin")
ALLOWED = frozenset(KEYS + CONTEXT)

# Endpoint/unit pairs the reference engine can actually emit. Anything else is
# not a prediction this model is allowed to make.
SUPPORTED_ENDPOINTS = {
    "practice_questions": "questions",
    "threshold_attainment": "proportion",
    "first_response_seconds": "seconds",
    "assessment_accuracy": "proportion",
}

# Intervention classes the simulation can represent by changing a knob. These
# are simulation contrasts, not validated causal effects.
SUPPORTED_INTERVENTIONS = {
    "stopping_rule_consecutive_correct",
    "practice_item_order",
    "practice_assessment_allocation",
    "practice_length_cap",
    "assessment_length",
    "baseline_context_ablation",
}

# Fields whose presence would mean an outcome leaked into the design manifest.
OUTCOME_TOKENS = re.compile(
    r"(^|_)(mean|median|var|variance|sd|stdev|effect|outcome|result|score|"
    r"p_?value|ci|interval|n_control|n_treatment|arm_summary|treatment_effect)($|_)",
    re.IGNORECASE,
)


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _key(row):
    vals = tuple(row.get(k) for k in KEYS)
    if any(not isinstance(v, str) or not v.strip() for v in vals):
        raise ValueError("invalid or missing trial identity")
    if vals[1] == vals[2]:
        raise ValueError("control and treatment must differ")
    return vals


def validate_designs(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("designs must be a non-empty list")
    seen = set()
    normalized = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each design must be an object")
        extra = set(row) - ALLOWED
        if extra:
            raise ValueError(f"unexpected design fields: {sorted(extra)}")
        for field in row:
            if OUTCOME_TOKENS.search(field):
                raise ValueError(f"outcome-like field rejected: {field}")
        missing = set(ALLOWED) - set(row)
        if missing:
            raise ValueError(f"missing design fields: {sorted(missing)}")
        if not isinstance(row["intervention"], str) or not row["intervention"].strip():
            raise ValueError("intervention is required")
        if not isinstance(row["population"], str) or not row["population"].strip():
            raise ValueError("population is required")
        if type(row["practical_margin"]) not in (int, float):
            raise ValueError("practical_margin must be numeric")
        if not math.isfinite(row["practical_margin"]) or row["practical_margin"] < 0:
            raise ValueError("practical_margin must be nonnegative")
        k = _key(row)
        if k in seen:
            raise ValueError("duplicate trial contrast")
        seen.add(k)
        normalized.append({k2: row[k2] for k2 in ALLOWED})
    payload = {"schema": "iel-outcome-free-designs-v1", "designs": normalized}
    return {"payload": payload, "sha256": hashlib.sha256(canonical(payload)).hexdigest()}


def classify(row):
    """Return (supported, reason) for one design, using engine capabilities."""
    endpoint, unit = row["endpoint"], row["unit"]
    if SUPPORTED_ENDPOINTS.get(endpoint) != unit:
        return False, f"endpoint/unit not emitted by the engine: {endpoint}/{unit}"
    if row["intervention"] not in SUPPORTED_INTERVENTIONS:
        return False, f"intervention not representable: {row['intervention']}"
    return True, "representable simulation contrast"


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("designs")
    v.add_argument("--out")
    c = sub.add_parser("classify")
    c.add_argument("designs")
    args = parser.parse_args(argv)
    rows = json.loads(Path(args.designs).read_text())
    if args.cmd == "validate":
        result = validate_designs(rows)
        if args.out:
            Path(args.out).write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps({"sha256": result["sha256"], "designs": len(result["payload"]["designs"])}))
    else:
        manifest = validate_designs(rows)["payload"]["designs"]
        out = []
        for row in manifest:
            ok, reason = classify(row)
            out.append({"trial_id": row["trial_id"], "supported": ok, "reason": reason})
        print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
