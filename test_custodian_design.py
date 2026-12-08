"""Tests for the outcome-free custodian validator and support classifier."""

from __future__ import annotations

import unittest

from custodian_design import classify, validate_designs

BASE = {
    "trial_id": "t-001",
    "control": "arm-a",
    "treatment": "arm-b",
    "endpoint": "assessment_accuracy",
    "unit": "proportion",
    "intervention": "stopping_rule_consecutive_correct",
    "population": "middle-school proportional reasoning",
    "practical_margin": 0.05,
}


def design(**over):
    row = dict(BASE)
    row.update(over)
    return row


class ValidatorTests(unittest.TestCase):
    def test_accepts_outcome_free_design(self) -> None:
        result = validate_designs([design()])
        self.assertEqual(result["payload"]["schema"], "iel-outcome-free-designs-v1")
        self.assertEqual(len(result["sha256"]), 64)
        self.assertEqual(len(result["payload"]["designs"]), 1)

    def test_rejects_outcome_field(self) -> None:
        with self.assertRaises(ValueError):
            validate_designs([design(mean_control=0.5)])
        with self.assertRaises(ValueError):
            validate_designs([design(treatment_effect=0.1)])
        with self.assertRaises(ValueError):
            validate_designs([design(n_treatment=100)])

    def test_rejects_duplicate_contrast(self) -> None:
        with self.assertRaises(ValueError):
            validate_designs([design(), design()])

    def test_rejects_same_arm(self) -> None:
        with self.assertRaises(ValueError):
            validate_designs([design(treatment="arm-a")])

    def test_rejects_missing_context(self) -> None:
        row = design()
        row.pop("population")
        with self.assertRaises(ValueError):
            validate_designs([row])

    def test_rejects_negative_margin(self) -> None:
        with self.assertRaises(ValueError):
            validate_designs([design(practical_margin=-0.1)])

    def test_rejects_nonfinite_margin(self) -> None:
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(ValueError):
                validate_designs([design(practical_margin=value)])


class ClassifierTests(unittest.TestCase):
    def test_supported_contrast(self) -> None:
        ok, reason = classify(design())
        self.assertTrue(ok, reason)

    def test_unsupported_intervention(self) -> None:
        ok, reason = classify(design(intervention="hint_timing"))
        self.assertFalse(ok)
        self.assertIn("not representable", reason)

    def test_unsupported_endpoint(self) -> None:
        ok, reason = classify(design(endpoint="retention_7day", unit="proportion"))
        self.assertFalse(ok)
        self.assertIn("not emitted", reason)

    def test_unit_mismatch(self) -> None:
        ok, _ = classify(design(endpoint="assessment_accuracy", unit="seconds"))
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main(verbosity=2)
