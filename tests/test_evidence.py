import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from workbench import cli, config, runner
from workbench.integrity import verify
from workbench.runner import scientific_close_enough


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_cross_version_float_drift_within_tolerance_only(self):
        ok, detail = scientific_close_enough({"a": [0.1, 1e-7]}, {"a": [0.1 + 1e-8, 1e-7 + 5e-8]})
        self.assertTrue(ok)
        self.assertLess(detail["max_abs_difference"], 1e-6)
        bad, reason = scientific_close_enough({"a": 0.1}, {"a": 0.1 + 1e-5})
        self.assertFalse(bad)
        self.assertEqual(reason["reason"], "numeric drift exceeds tolerance")
        self.assertFalse(scientific_close_enough({"flag": True}, {"flag": 1})[0])

    def test_failed_discovery_tests_stop_execution(self):
        with patch.object(runner, "run_command", return_value={"returncode": 1, "stderr": "failure"}) as call:
            result = runner.run_experiment("IEL-010", out_dir=self.root / "run")
            self.assertEqual(result["manifest"]["status"], "failed")
            call.assert_called_once()

    def test_report_and_manifest_receipts(self):
        path = self.root / "run"
        runner.run_experiment("IEL-009", out_dir=path, execute=False)
        receipt = verify(path)
        with self.assertRaises(ValueError):
            verify(path, "0" * 64)
        (path / "report.md").write_text("changed")
        with self.assertRaises(ValueError):
            verify(path, receipt)

    def test_configuration_cannot_misrepresent_execution(self):
        for field, value in (("experiment_id", "IEL-010"), ("seed", 4), ("parameters", {"n": 10})):
            cfg = config.default_config("IEL-009")
            cfg[field] = value
            file = self.root / "config"
            file.write_text(json.dumps(cfg))
            with self.assertRaises(ValueError):
                runner.run_experiment("IEL-009", file, self.root / "run")

    def test_preserve_existing_destination(self):
        marker = self.root / "keep"
        marker.touch()
        self.assertEqual(cli.main(["export", "--run", str(self.root), "--out", str(self.root)]), 2)
        self.assertTrue(marker.exists())


@unittest.skipUnless(importlib.util.find_spec("runtime") and importlib.util.find_spec("jsonschema"),
                     "requires IdentityOS checkout and jsonschema")
class Study(unittest.TestCase):
    def setUp(self):
        from workbench import study
        self.s = study
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Path(tmp.name) / "study"
        d = study.ROOT / "example_synthetic"
        self.args = [study.read(d / (name + ".json")) for name in ("task", "predictions", "baseline")]
        self.truth = d / "outcomes.json"

    def freeze(self):
        return self.s.freeze(self.store, *self.args, 2, "synthetic test")

    def test_paired_score_and_recovery(self):
        receipt = self.freeze()
        report = self.s.evaluate(self.store, receipt, self.truth)
        self.assertAlmostEqual(report["mean_paired_brier_candidate_minus_baseline"], -0.17791666666666667)
        self.assertTrue(report["synthetic_declared"])
        with self.assertRaises(FileExistsError):
            self.freeze()
        with self.assertRaises(ValueError):
            self.s.restore(self.store, "0" * 64)
        db = self.s.JSONFileBackend(root_dir=str(self.store))
        env = db.load(self.s.IDENTITY, "latest")
        env["data"]["candidate"][0]["prediction"] = "negative"
        db.save(self.s.IDENTITY, "latest", env)
        with self.assertRaises(ValueError):
            self.s.evaluate(self.store, receipt, self.truth)

    def test_reject_threshold_change_and_boolean_effect(self):
        receipt = self.freeze()
        file = self.store.parent / "changed"
        for threshold, effect in ((3, 6), (2, True)):
            data = self.s.read(self.truth)
            data["materiality_threshold_pp"] = threshold
            data["effects"]["syn-001"] = effect
            file.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                self.s.evaluate(self.store, receipt, file)

    def test_exact_paired_and_safety(self):
        yes = dict(correct=True, truth="positive", prediction="positive", material=True, abstain=False)
        no = dict(yes, correct=False, prediction="negative")
        result = self.s.paired([yes]*6, [no]*6, True)
        self.assertAlmostEqual(result["exact_mcnemar_two_sided"], 2/64)
        self.assertIsNone(result["paired_percentile_95"])
        self.assertEqual(result["baseline"]["wrong_per_material"], 1)
        self.assertGreater(result["candidate"]["wrong_per_material_clopper_pearson_95"][1], 0)
        mixed = self.s.paired([yes, no], [no, yes], True)
        self.assertEqual(mixed["paired_percentile_95"], [-1, 1])
        self.assertEqual(mixed["exact_mcnemar_two_sided"], 1)
        self.assertNotIn("exact_mcnemar_two_sided", self.s.paired([yes], [no], False))

    def test_duplicate_keys(self):
        file = self.store.parent / "bad"
        file.write_text('{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            self.s.read(file)

    def test_outcome_field_and_incomplete_baseline(self):
        import jsonschema
        self.args[0][0]["effect"] = 1
        with self.assertRaises(jsonschema.ValidationError):
            self.freeze()
        del self.args[0][0]["effect"]
        self.args[2].pop()
        with self.assertRaises(ValueError):
            self.freeze()
