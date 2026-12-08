"""Tests for the aggregate-result comparison helper."""

from __future__ import annotations

import unittest

from compare_results import compare


BASE = {
    "dataset_sha256": "abc",
    "protocol_sha256": "def",
    "training_rows": 10,
    "training_students": 2,
    "learners_per_arm": 4,
    "skills": 8,
    "arms": {"2": {"questions": 1.0}},
    "contrasts": {"a": {"low": -1, "high": 1}},
}


class CompareTests(unittest.TestCase):
    def test_identical(self) -> None:
        self.assertTrue(compare(BASE, dict(BASE))["exact"])

    def test_detects_metric_drift(self) -> None:
        other = dict(BASE, arms={"2": {"questions": 1.0000001}})
        result = compare(BASE, other)
        self.assertFalse(result["exact"])
        self.assertIn("arms: differs", result["diffs"])

    def test_detects_missing_field(self) -> None:
        other = dict(BASE)
        other.pop("training_rows")
        self.assertFalse(compare(BASE, other)["exact"])

    def test_custom_fields(self) -> None:
        other = dict(BASE, training_rows=999)
        self.assertTrue(compare(BASE, other, ("dataset_sha256",))["exact"])
        self.assertFalse(compare(BASE, other, ("training_rows",))["exact"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
