#!/usr/bin/env python3
"""Tests for the independent scorer. Standard library only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import score  # noqa: E402


def load(name):
    with open(os.path.join(HERE, "example_synthetic", name), encoding="utf-8") as fh:
        return json.load(fh)


class TruthTests(unittest.TestCase):
    def test_positive_at_threshold(self):
        self.assertEqual(score.derive_truth(2.0, 2.0), "positive")

    def test_negative_at_threshold(self):
        self.assertEqual(score.derive_truth(-2.0, 2.0), "negative")

    def test_null_inside_threshold(self):
        self.assertEqual(score.derive_truth(1.99, 2.0), "no_material_difference")

    def test_zero_is_null(self):
        self.assertEqual(score.derive_truth(0.0, 2.0), "no_material_difference")


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.report = score.score(
            load("task.json"), load("outcomes.json"), load("predictions.json")
        )

    def test_counts(self):
        self.assertEqual(self.report["n_tasks"], 4)
        self.assertEqual(self.report["n_material"], 3)
        self.assertEqual(self.report["n_null"], 1)
        self.assertEqual(self.report["abstained"], 1)

    def test_accuracy(self):
        self.assertAlmostEqual(self.report["accuracy_all"], 0.5)
        self.assertAlmostEqual(self.report["accuracy_decided"], 2 / 3)
        self.assertAlmostEqual(self.report["abstention_rate"], 0.25)

    def test_branches(self):
        self.assertAlmostEqual(self.report["sign_accuracy_material"], 1 / 3)
        self.assertAlmostEqual(self.report["null_accuracy"], 1.0)

    def test_brier(self):
        # syn-001 .06; syn-002 (abstain but probabilities supplied) .515;
        # syn-003 .24; syn-004 1.14. Mean = 1.955 / 4.
        self.assertAlmostEqual(self.report["mean_brier"], 1.955 / 4)

    def test_cli_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "report.json")
            proc = subprocess.run(
                [
                    sys.executable,
                    os.path.join(HERE, "score.py"),
                    "--tasks", os.path.join(HERE, "example_synthetic", "task.json"),
                    "--outcomes", os.path.join(HERE, "example_synthetic", "outcomes.json"),
                    "--predictions", os.path.join(HERE, "example_synthetic", "predictions.json"),
                    "--out", out,
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(out, encoding="utf-8") as fh:
                cli = json.load(fh)
        self.assertAlmostEqual(cli["accuracy_all"], 0.5)


class InvalidTests(unittest.TestCase):
    def test_missing_prediction_refused(self):
        with self.assertRaises(SystemExit):
            score.score(
                load("task.json"),
                load("outcomes.json"),
                load("predictions.json")[:-1],
            )

    def test_missing_prediction_can_be_abstain(self):
        report = score.score(
            load("task.json"),
            load("outcomes.json"),
            load("predictions.json")[:-1],
            allow_missing_as_abstain=True,
        )
        self.assertEqual(report["abstained"], 2)

    def test_bad_probability_sum_refused(self):
        bad = [dict(load("predictions.json")[0])]
        bad[0]["probabilities"] = {
            "positive": 0.9,
            "negative": 0.9,
            "no_material_difference": 0.0,
        }
        with self.assertRaises(SystemExit):
            score.score(load("task.json"), load("outcomes.json"), bad)

    def test_unknown_outcome_refused(self):
        outcomes = load("outcomes.json")
        outcomes["effects"]["syn-999"] = 1.0
        with self.assertRaises(SystemExit):
            score.score(load("task.json"), outcomes, load("predictions.json"))

    def test_zero_threshold_refused(self):
        with self.assertRaises(SystemExit):
            score.derive_truth(0.0, 0.0)
        outcomes = load("outcomes.json")
        outcomes["materiality_threshold_pp"] = 0.0
        with self.assertRaises(SystemExit):
            score.score(load("task.json"), outcomes, load("predictions.json"))

    def test_nonfinite_threshold_refused(self):
        with self.assertRaises(SystemExit):
            score.derive_truth(1.0, float("nan"))
        with self.assertRaises(SystemExit):
            score.derive_truth(1.0, float("inf"))


if __name__ == "__main__":
    unittest.main()
