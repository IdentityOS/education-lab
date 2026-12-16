"""Acceptance tests for the workbench core: registry, config, CLI, provenance."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from workbench import config as configlib
from workbench import registry
from workbench.runner import _scientific_content_sha256, run_experiment
from workbench.util import read_json, sha256_file


class RegistryTests(unittest.TestCase):
    def test_registry_loads_and_validates(self):
        data = registry.load()
        self.assertEqual(data["schema_version"], "1.0")
        ids = [e["id"] for e in data["experiments"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("IEL-011", ids)
        self.assertIn("ETRIALS-RETRO-1", ids)

    def test_every_entry_declares_evidence_and_limitations(self):
        for exp in registry.list_experiments():
            self.assertTrue(exp["evidence_class"])
            self.assertTrue(exp["results"]["limitations"])
            self.assertIn("restricted", exp["dataset"])
            self.assertIn(exp["reproducibility"]["tier"], {"R1", "R1-candidate", "R2"})

    def test_unknown_experiment_raises(self):
        with self.assertRaises(KeyError):
            registry.get("NOT-AN-EXPERIMENT")


class ConfigTests(unittest.TestCase):
    def test_validation_rejects_bad_configs(self):
        cases = [
            ({}, "schema_version"),
            ({"schema_version": "1.0", "experiment_id": "", "mode": "synthetic"}, "experiment_id"),
            ({"schema_version": "1.0", "experiment_id": "X", "mode": "wrong"}, "mode"),
            ({"schema_version": "1.0", "experiment_id": "X", "mode": "synthetic",
              "parameters": []}, "parameters"),
        ]
        for config, expected in cases:
            errors = " ".join(configlib.validate(config))
            self.assertIn(expected, errors, config)

    def test_freeze_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            frozen, digest = configlib.freeze(configlib.default_config("IEL-009"), out)
            self.assertEqual(len(digest), 64)
            self.assertEqual(configlib.verify_frozen(out), digest)
            self.assertEqual(frozen["freeze"]["digest"], digest)
            path = out / "config.json"
            path.write_text(path.read_text().replace('"IEL-009"', '"IEL-010"'))
            with self.assertRaises(ValueError):
                configlib.verify_frozen(out)


class ContentHashTests(unittest.TestCase):
    def test_environment_and_elapsed_are_not_scientific_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.json", Path(tmp) / "b.json"
            base = {"gates": {"G1": True}, "per_world": [1.0], "versions": {"numpy": "2.3.5"}, "elapsed": 1.0}
            other = {"gates": {"G1": True}, "per_world": [1.0], "versions": {"numpy": "9.9.9"}, "elapsed": 99.0}
            a.write_text(json.dumps(base))
            b.write_text(json.dumps(other))
            self.assertEqual(_scientific_content_sha256(a), _scientific_content_sha256(b))
            b.write_text(json.dumps({**other, "gates": {"G1": False}}))
            self.assertNotEqual(_scientific_content_sha256(a), _scientific_content_sha256(b))


class RunnerTests(unittest.TestCase):
    def test_frozen_only_run_records_provenance_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            result = run_experiment("IEL-011", out_dir=out, execute=False)
            self.assertEqual(result["manifest"]["status"], "frozen_only")
            manifest = read_json(out / "manifest.json")
            self.assertEqual(manifest["experiment_id"], "IEL-011")
            self.assertEqual(len(manifest["config_sha256"]), 64)
            for name, digest in manifest["outputs"].items():
                self.assertEqual(sha256_file(out / name), digest, name)
            self.assertTrue((out / "report.md").exists())
            self.assertFalse(manifest["git_dirty"] is None)

    def test_restricted_experiment_is_blocked_not_faked(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_experiment("IEL-002", out_dir=Path(tmp) / "run")
            self.assertEqual(result["manifest"]["status"], "blocked")
            self.assertIn("restricted", json.dumps(result["manifest"]["outcome"]).lower())

    def test_human_benchmark_without_data_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ETRIALS_DATA_DIR", None)
            result = run_experiment("ETRIALS-RETRO-1", out_dir=Path(tmp) / "run", data_dir=None)
            self.assertEqual(result["manifest"]["status"], "blocked")
            self.assertIn("ETRIALS_DATA_DIR", result["manifest"]["outcome"]["reason"])

    def test_interrupted_execution_is_recorded_but_not_completed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            with mock.patch("workbench.runner._run_009", side_effect=KeyboardInterrupt):
                result = run_experiment("IEL-009", out_dir=out)
            self.assertEqual(result["manifest"]["status"], "interrupted")
            self.assertTrue((out / "manifest.json").exists())
            self.assertIn("not a completed run", result["manifest"]["outcome"]["reason"])

    def test_export_writes_a_package_without_raw_data(self):
        from workbench import cli
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            run_experiment("IEL-011", out_dir=out, execute=False)
            export = Path(tmp) / "export"
            args = mock.Mock(run=str(out), out=str(export))
            self.assertEqual(cli.cmd_export(args), 0)
            for name in ("config.json", "manifest.json", "report.md", "registry-entry.json", "README.md"):
                self.assertTrue((export / name).exists(), name)

    def test_human_cli_refuses_to_overwrite_output(self):
        from workbench import cli
        with tempfile.TemporaryDirectory() as tmp:
            args = mock.Mock(data_dir=str(Path(tmp)), out=str(Path(tmp)))
            self.assertEqual(cli.cmd_human(args), 2)

    def test_existing_run_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            out.mkdir()
            with self.assertRaises(FileExistsError):
                run_experiment("IEL-009", out_dir=out, execute=False)


if __name__ == "__main__":
    unittest.main()
