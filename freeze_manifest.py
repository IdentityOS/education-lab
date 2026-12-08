"""Freeze the model/protocol/dataset digests before any external outcomes.

This is the tamper-evident half of the blinding procedure. It records what
would be scored, so a later prediction cannot silently change the model. It is
**not** a trusted timestamp, and it does not prove blinding. Only the
independent custodian separation can do that.

Predictions are deliberately marked as not frozen: no custodian-certified
outcome-free design manifest exists yet.

Usage:
    python freeze_manifest.py results_v05.json p100-result.json --out MODEL_MANIFEST_V05.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

SDK = {
    "package": "identityos",
    "version": "2.1.0",
    "source_pin": "91ae328e69b3edf14491ac85c8e3b27ed5fd661f",
}


def build(results, native):
    return {
        "schema": "iel-model-manifest-v1",
        "model": "unchanged v0.2 empirical joint-event resampler",
        "reference_code": "learner_engine.py",
        "reference_code_sha256": hashlib.sha256(
            Path(__file__).with_name("learner_engine.py").read_bytes()
        ).hexdigest(),
        "protocol": {
            "file": "PROTOCOL_V05.md",
            "sha256": results["protocol_sha256"],
        },
        "dataset": {
            "name": "ASSISTments 2009-2010 skill builder (local copy, not redistributed)",
            "sha256": results["dataset_sha256"],
            "clean_rows": native["measurements"]["clean_rows"],
            "training_rows": results["training_rows"],
            "training_students": results["training_students"],
            "held_out_rows": results["held_out_rows"],
        },
        "model_fingerprint_sha256": native["model_sha256"],
        "native_sdk": SDK,
        "external_outcomes_observed": False,
        "predictions_frozen": False,
        "predictions_frozen_reason": (
            "No custodian-certified outcome-free design manifest has been supplied. "
            "Generating trial predictions now would risk contamination."
        ),
        "blinding_note": (
            "A hash is integrity evidence, not proof of blinding or of a trusted "
            "timestamp. Do not describe later scoring as independent validation if "
            "outcomes were already known."
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("results")
    parser.add_argument("native")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    results = json.loads(Path(args.results).read_text())
    native = json.loads(Path(args.native).read_text())
    manifest = build(results, native)
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False)
    Path(args.out).write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({
        "out": args.out,
        "sha256": hashlib.sha256(encoded.encode()).hexdigest(),
        "model_fingerprint_sha256": manifest["model_fingerprint_sha256"],
        "protocol_sha256": manifest["protocol"]["sha256"],
        "predictions_frozen": manifest["predictions_frozen"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
