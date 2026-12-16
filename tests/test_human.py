"""Tests for the retrospective human-data benchmark's data handling and metrics."""
from __future__ import annotations

import csv
import math
import tempfile
import unittest
from pathlib import Path

from workbench.human import etrials


def write_csv(path: Path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


class ContrastAggregationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        header = ["experiment_id", "independent_measure_pair", "student_id", "condition",
                  "normalized_student_learning", "assignment_completed"]
        rows = []
        # Experiment A: two students per arm, effect +0.30.
        for i, value in enumerate((0.0, 0.2)):
            rows.append(["A", "X vs. Y", f"a0{i}", "0", value, "1"])
        for i, value in enumerate((0.3, 0.5)):
            rows.append(["A", "X vs. Y", f"a1{i}", "1", value, "1"])
        # Byte-identical contrast under a second label must be deduplicated.
        for i, value in enumerate((0.0, 0.2)):
            rows.append(["A", "X vs. Y (duplicate label)", f"a0{i}", "0", value, "1"])
        for i, value in enumerate((0.3, 0.5)):
            rows.append(["A", "X vs. Y (duplicate label)", f"a1{i}", "1", value, "1"])
        # Experiment B: effect -0.10.
        for i, value in enumerate((0.4, 0.4)):
            rows.append(["B", "X vs. Y", f"b0{i}", "0", value, "0"])
        for i, value in enumerate((0.3, 0.3)):
            rows.append(["B", "X vs. Y", f"b1{i}", "1", value, "0"])
        write_csv(self.dir / "processed_experiment_data.csv", header, rows)
        write_csv(self.dir / "experiment_descriptions.csv",
                  ["Experiment ID", "Research Question Category"],
                  [["A", "Scaffolding"], ["B", "Choice"]])

    def tearDown(self):
        self.tmp.cleanup()

    def test_load_contrasts_aggregates_and_deduplicates(self):
        categories = etrials.load_categories(self.dir / "experiment_descriptions.csv")
        contrasts = etrials.load_contrasts(
            self.dir / "processed_experiment_data.csv", categories, min_per_arm=2)
        self.assertEqual(len(contrasts), 2)
        by_exp = {c["experiment_id"]: c for c in contrasts}
        self.assertAlmostEqual(by_exp["A"]["effect"], 0.3)
        self.assertAlmostEqual(by_exp["B"]["effect"], -0.1)
        self.assertEqual(by_exp["A"]["category"], "Scaffolding")
        self.assertEqual(by_exp["B"]["completed0"], 0.0)
        self.assertEqual(len({c["fingerprint"] for c in contrasts}), 2)

    def test_small_arms_are_excluded(self):
        categories = {}
        contrasts = etrials.load_contrasts(
            self.dir / "processed_experiment_data.csv", categories, min_per_arm=3)
        self.assertEqual(contrasts, [])

    def test_split_holds_out_whole_experiments(self):
        categories = etrials.load_categories(self.dir / "experiment_descriptions.csv")
        contrasts = etrials.load_contrasts(
            self.dir / "processed_experiment_data.csv", categories, min_per_arm=2)
        split = etrials.split_contrasts(contrasts, "seed", 1)
        self.assertEqual(len(split["train_experiments"]), 1)
        self.assertEqual(len(split["test_experiments"]), 1)
        self.assertFalse({c["experiment_id"] for c in split["train"]} &
                         {c["experiment_id"] for c in split["test"]})
        self.assertEqual(len(split["train"]) + len(split["test"]), len(contrasts))


class MetricTests(unittest.TestCase):
    def test_wilson_interval_bounds(self):
        lo, hi = etrials._wilson(5, 10)
        self.assertTrue(0 <= lo < 0.5 < hi <= 1)
        self.assertEqual(etrials._wilson(0, 0), [0.0, 1.0])

    def test_material_accuracy_counts_abstention_as_failure(self):
        predictions = [
            {"experiment_id": "A", "pair": "p", "truth": 0.10, "prediction": 0.05,
             "ci_low": 0.0, "ci_high": 0.1, "abstain": False, "sign_correct": True},
            {"experiment_id": "A", "pair": "q", "truth": -0.10, "prediction": 0.0,
             "ci_low": -0.05, "ci_high": 0.05, "abstain": True, "sign_correct": False},
            {"experiment_id": "B", "pair": "r", "truth": 0.001, "prediction": -0.05,
             "ci_low": -0.1, "ci_high": 0.0, "abstain": False, "sign_correct": False},
        ]
        m = etrials.metrics(predictions, threshold=0.02)
        self.assertEqual(m["n_material"], 2)
        self.assertAlmostEqual(m["sign_accuracy_material"], 0.5)
        self.assertAlmostEqual(m["abstention_rate"], 1 / 3)
        self.assertAlmostEqual(m["mae_effect"], (0.05 + 0.10 + 0.051) / 3)

    def test_design_matrix_does_not_know_unseen_categories(self):
        seen = [{"experiment_id": "A", "pair": "Video vs. Text", "n0": 10, "n1": 10},
                {"experiment_id": "B", "pair": "Video vs. Text", "n0": 20, "n1": 20}]
        categories = {"A": "Scaffolding", "B": "Unseen Category"}
        tokens = etrials._token_features("Video vs. Text")
        rows = etrials._design_matrix(seen, categories, tokens, ["Scaffolding"])
        # intercept + log n + 1 category + tokens; the unseen category is all zeros.
        self.assertEqual(len(rows[0]), 2 + 1 + len(tokens))
        self.assertEqual(rows[1][2], 0.0)
        self.assertAlmostEqual(rows[0][1], math.log(20))
        self.assertAlmostEqual(rows[1][1], math.log(40))

    def test_cluster_bootstrap_is_deterministic(self):
        import random
        predictions = [{"experiment_id": str(i % 3), "prediction": 0.0, "truth": 0.01 * i}
                       for i in range(9)]
        a = etrials._cluster_bootstrap_mae(predictions, random.Random(7), n=100)
        b = etrials._cluster_bootstrap_mae(predictions, random.Random(7), n=100)
        self.assertEqual(a, b)
        self.assertLessEqual(a[0], a[1])


if __name__ == "__main__":
    unittest.main()
