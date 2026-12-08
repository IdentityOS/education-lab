"""Combine native equivalence result files into one sanitized evidence artifact.

The inputs are the per-tier ``*-result.json`` files produced by
``native_equivalence.py``. The output contains only measurements, comparison
counts, lineage and compatibility booleans, and hashes. It never contains raw
learner events, student identifiers, checkpoints, or identity store contents.

Usage:
    python summarize_native.py p30-result.json p100-result.json p1024-result.json \
        --out results_v05_native.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

# Fields that are safe to publish and useful for reproducibility.
MEASUREMENT_KEYS = (
    "profiles",
    "clean_rows",
    "fit_ms",
    "standalone_ms",
    "native_setup_ms",
    "child_wall_ms",
    "parent_peak_rss_kb",
    "create_ms_median",
    "create_ms_p95",
    "fork_ms_median",
    "fork_ms_p95",
    "storage_bytes",
    "identities",
)
CHILD_KEYS = (
    "wall_ms",
    "peak_rss_kb",
    "restore_ms_median",
    "restore_ms_p95",
    "commit_ms_median",
    "commit_ms_p95",
    "restores",
    "commits",
)


def sanitize(result):
    measurements = result["measurements"]
    child = measurements.get("child", {})
    compatibility = dict(result["compatibility"])
    if "stale_commit_rejected" in compatibility:
        compatibility["invalid_transition_rejected"] = compatibility.pop("stale_commit_rejected")
    return {
        "profiles": result["profiles"],
        "arms": result["arms"],
        "identities": result["identities"],
        "status": result["status"],
        "model_sha256": result["model_sha256"],
        "comparison": result["comparison"],
        "lineage": result["lineage"],
        "compatibility": compatibility,
        "measurements": {k: measurements[k] for k in MEASUREMENT_KEYS if k in measurements},
        "child": {k: child[k] for k in CHILD_KEYS if k in child},
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    tiers = []
    for path in args.inputs:
        result = json.loads(Path(path).read_text())
        tiers.append(sanitize(result))
    tiers.sort(key=lambda r: r["profiles"])

    payload = {
        "schema": "iel-native-equivalence-evidence-v1",
        "sdk": {
            "package": "identityos",
            "version": "2.1.0",
            "source_pin": "91ae328e69b3edf14491ac85c8e3b27ed5fd661f",
            "backend": "runtime.persistence.JSONFileBackend",
            "namespace": "iel:learner:v1",
        },
        "definition": (
            "standalone reference loop vs native identities persisted through the "
            "pinned SDK, resumed in a fresh interpreter, compared at event, "
            "checkpoint and aggregate level"
        ),
        "tiers": tiers,
        "all_pass": all(t["status"] == "PASS" for t in tiers),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    Path(args.out).write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({
        "out": str(Path(args.out)),
        "sha256": hashlib.sha256(encoded.encode()).hexdigest(),
        "tiers": [t["profiles"] for t in tiers],
        "all_pass": payload["all_pass"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
