"""Tests for the pre-outcome model/protocol freeze manifest."""

from __future__ import annotations

import unittest

from freeze_manifest import build


RESULTS = {
    "protocol_sha256": "p" * 64,
    "dataset_sha256": "d" * 64,
    "training_rows": 10,
    "training_students": 2,
    "held_out_rows": 3,
}
NATIVE = {"model_sha256": "m" * 64, "measurements": {"clean_rows": 13}}


class ManifestTests(unittest.TestCase):
    def test_manifest_binds_hashes(self) -> None:
        m = build(RESULTS, NATIVE)
        self.assertEqual(m["protocol"]["sha256"], "p" * 64)
        self.assertEqual(m["dataset"]["sha256"], "d" * 64)
        self.assertEqual(m["model_fingerprint_sha256"], "m" * 64)
        self.assertEqual(len(m["reference_code_sha256"]), 64)

    def test_predictions_not_claimed_frozen(self) -> None:
        m = build(RESULTS, NATIVE)
        self.assertFalse(m["external_outcomes_observed"])
        self.assertFalse(m["predictions_frozen"])
        self.assertTrue(m["predictions_frozen_reason"])

    def test_no_raw_rows_present(self) -> None:
        m = build(RESULTS, NATIVE)
        text = str(m)
        self.assertNotIn("user_id", text)
        self.assertNotIn("skill_id", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
