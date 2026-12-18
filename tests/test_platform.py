"""Tests for the extensible local-first research platform (v2)."""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

from workbench.demos import abc_practice as demo
from workbench.extensions import PluginContractError, discover_plugins, validate_plugin_manifest
from workbench.lab import LabManager, WorkbenchError
from workbench.runs import scientific_result_sha256

REPO = Path(__file__).resolve().parents[1]
SDK = Path("/tmp/opencode/iel-sdk")
if SDK.exists() and str(SDK) not in os.environ.get("PYTHONPATH", ""):
    os.environ["PYTHONPATH"] = str(SDK) + os.pathsep + os.environ.get("PYTHONPATH", "")


def wait_job(mgr, job_id, timeout=60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        job = mgr.inspect_job(job_id)
        if job["status"] not in ("queued", "running"):
            return job
        time.sleep(0.05)
    raise AssertionError(f"job {job_id} did not finish")


class ExtensionTests(unittest.TestCase):
    def test_builtin_plugin_manifest_declares_scope(self):
        reg = discover_plugins()
        self.assertEqual(reg.errors, [])
        self.assertIn("abc-practice", reg.plugins)
        manifest = validate_plugin_manifest(reg.get("abc-practice"))
        self.assertTrue(manifest["not_human_validation"])
        self.assertIn("synthetic", manifest["evidence_class"])
        self.assertTrue(manifest["limitations"])
        self.assertEqual(set(manifest["arms"]), {"A", "B", "C"})

    def test_plugin_without_not_human_validation_is_rejected(self):
        p = copy.copy(discover_plugins().get("abc-practice"))
        p.not_human_validation = False
        with self.assertRaises(PluginContractError):
            validate_plugin_manifest(p)

    def test_protocol_disjoint_population_and_confirmation_requires_freeze(self):
        p = discover_plugins().get("abc-practice")
        with self.assertRaises(ValueError):
            p.default_protocol("SEP-1", "Separation", "", {
                "development_size": 4, "confirmation_size": 4,
                "development_seed_start": 10, "confirmation_seed_start": 10,
            })
        good = p.default_protocol("SEP-2", "Separation", "", {
            "development_size": 4, "confirmation_size": 4,
            "development_seed_start": 10, "confirmation_seed_start": 20,
        })
        overlap = copy.deepcopy(good)
        overlap["populations"]["confirmation"]["seed_start"] = 10
        with self.assertRaises(ValueError):
            p.freeze_protocol(overlap)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                p.run_split(good, "confirmation", store_root=Path(tmp) / "store")
        frozen = p.freeze_protocol(good, frozen_at="2026-12-16")
        self.assertEqual(frozen["status"], "frozen_before_confirmation")
        self.assertEqual(frozen["native_sdk_pinned_commit"], "9e12b149b76a5c1ee57c694e3d5571194f2c56a6")
        self.assertEqual(set(frozen["code_sha256"]), set(demo.SCIENTIFIC_CODE_FILES))

    def test_external_plugin_discovered_by_path_and_runs_without_core_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugin_file = Path(tmp) / "my_plugin.py"
            plugin_file.write_text(textwrap.dedent('''
                import hashlib
                from pathlib import Path
                class MyPlugin:
                    plugin_id = "mini-exposure"
                    api_version = "1"
                    title = "Mini exposure timing toy"
                    version = "0.1.0"
                    description = "Deterministic synthetic extension fixture."
                    evidence_class = "synthetic known-truth platform demonstration"
                    not_human_validation = True
                    limitations = ("Synthetic test fixture; no human evidence.",)
                    arms = {"A": "immediate", "B": "delayed"}
                    outcomes = ["score"]
                    option_fields = [{"name": "base", "label": "Base", "type": "integer", "default": 1, "min": 0, "max": 10}]
                    def code_hashes(self):
                        return {"my_plugin.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
                    def default_protocol(self, study_id, title, description, options):
                        base = options.get("base", 1)
                        return {"schema_version": "1.0", "study_id": study_id, "title": title,
                                "description": description, "question": "Does extension run?",
                                "hypothesis": "It runs deterministically.",
                                "evidence_class": self.evidence_class, "not_human_validation": True,
                                "status": "ready_for_freeze", "base": base,
                                "populations": {"development": {"seed_start": 1, "size": 2},
                                                "confirmation": {"seed_start": 90, "size": 2}},
                                "native_sdk_pinned_commit": "9e12b149b76a5c1ee57c694e3d5571194f2c56a6"}
                    def validate_protocol(self, protocol, *, require_frozen=False):
                        if protocol.get("schema_version") != "1.0":
                            raise ValueError("bad schema")
                        if protocol.get("not_human_validation") is not True:
                            raise ValueError("not_human_validation required")
                        if type(protocol.get("base")) is not int or not 0 <= protocol["base"] <= 10:
                            raise ValueError("base must be 0..10")
                        if require_frozen and protocol.get("status") != "frozen_before_confirmation":
                            raise ValueError("confirmation requires frozen protocol")
                        if require_frozen and protocol.get("code_sha256") != self.code_hashes():
                            raise ValueError("code changed after freeze")
                        return protocol
                    def freeze_protocol(self, protocol, frozen_at=None):
                        p = dict(self.validate_protocol(protocol))
                        p["status"] = "frozen_before_confirmation"
                        p["frozen_at"] = frozen_at or "2026-12-16"
                        p["code_sha256"] = self.code_hashes()
                        return self.validate_protocol(p, require_frozen=True)
                    def run_split(self, protocol, split, *, store_root, protocol_path=None, progress=None):
                        if progress: progress({"stage": "run", "completed": 1, "total": 1, "message": "mini"})
                        effect = protocol["base"] / 10.0 + (0.1 if split == "confirmation" else 0.0)
                        return {"study_id": protocol["study_id"], "split": split,
                                "evidence_class": protocol["evidence_class"], "not_human_validation": True,
                                "effect": effect, "n": 2, "store": str(store_root)}
                    def build_report(self, result, protocol, run_meta):
                        return f"# {protocol['title']}\\n\\nEffect: {result['effect']:.2f}; synthetic fixture.\\n"
                PLUGIN = MyPlugin()
            '''), encoding="utf-8")
            mgr = LabManager(Path(tmp) / "home", plugin_path=str(plugin_file))
            reg = mgr.plugins()
            self.assertEqual(reg.errors, [])
            self.assertIn("mini-exposure", reg.plugins)
            exp = mgr.create_experiment({
                "plugin_id": "mini-exposure", "study_id": "EXT-1", "title": "Extension run",
                "options": {"base": 4},
            })
            with self.assertRaises(WorkbenchError) as ctx:
                mgr.create_job({"experiment_id": exp["id"], "split": "development"})
            self.assertEqual(ctx.exception.code, "protocol_not_frozen")
            mgr.freeze_experiment(exp["id"])
            job = wait_job(mgr, mgr.create_job({"experiment_id": exp["id"], "split": "confirmation"})["id"])
            self.assertEqual(job["status"], "completed", job.get("error"))
            self.assertTrue(mgr.verify_job(job["id"])["verified"])
            result = json.loads((Path(job["job_dir"]) / "results.json").read_text())
            self.assertAlmostEqual(result["effect"], 0.5)
            self.assertIn("synthetic fixture", (Path(job["job_dir"]) / "report.md").read_text())
            mgr.shutdown()


class ScienceTests(unittest.TestCase):
    def test_simulator_is_deterministic_across_fresh_stores(self):
        p = discover_plugins().get("abc-practice")
        proto = p.default_protocol("DET-1", "Det", "", {
            "development_size": 4, "confirmation_size": 4,
            "development_seed_start": 1100, "confirmation_seed_start": 5000,
        })
        with tempfile.TemporaryDirectory() as tmp:
            a = p.run_split(proto, "development", store_root=Path(tmp) / "a")
            b = p.run_split(proto, "development", store_root=Path(tmp) / "b")
            self.assertEqual(scientific_result_sha256(a), scientific_result_sha256(b))
            # Deleting/corrupting store path metadata must not alter scientific content.
            b2 = copy.deepcopy(b)
            b2["population"]["store"] = "/different/path"
            b2["environment"] = {"python": "different"}
            b2["elapsed"] = 999.0
            self.assertEqual(scientific_result_sha256(a), scientific_result_sha256(b2))
            b2["paired_contrasts"]["B-C"]["outcomes"]["delayed_target"]["observed_mean_difference"] += 0.01
            self.assertNotEqual(scientific_result_sha256(a), scientific_result_sha256(b2))

    def test_failed_gate_is_reported_without_retuning(self):
        p = discover_plugins().get("abc-practice")
        proto = p.default_protocol("GATE-1", "Gates", "", {
            "development_size": 4, "confirmation_size": 4,
            "development_seed_start": 1100, "confirmation_seed_start": 5000,
        })
        with tempfile.TemporaryDirectory() as tmp:
            result = p.run_split(proto, "development", store_root=Path(tmp) / "s")
            gates = copy.deepcopy(proto["gates"])
            gates["G2_primary_ci"]["lower_bound"] = 99.0
            outcome = demo.evaluate_gates(result, gates)
            self.assertFalse(outcome["all_passed"])
            self.assertFalse(outcome["checks"]["G2_primary_ci_lower_gt_zero"]["passed"])
            self.assertIn("G1_truth_tolerance", outcome["checks"])
            self.assertEqual(proto["gates"]["G2_primary_ci"]["lower_bound"], 0.05)

    def test_confirmation_gate_toys_and_development_has_no_gates(self):
        p = discover_plugins().get("abc-practice")
        proto = p.default_protocol("SPLIT-1", "Split", "", {
            "development_size": 4, "confirmation_size": 4,
            "development_seed_start": 1100, "confirmation_seed_start": 5000,
        })
        with tempfile.TemporaryDirectory() as tmp:
            dev = p.run_split(proto, "development", store_root=Path(tmp) / "d")
            self.assertNotIn("gates", dev)
            self.assertEqual(dev["result_status"], "development_exploratory_not_confirmation")
            frozen = p.freeze_protocol(proto, frozen_at="2026-12-16")
            pth = Path(tmp) / "protocol.json"
            pth.write_text(json.dumps(frozen, sort_keys=True), encoding="utf-8")
            from workbench.util import sha256_file
            (Path(tmp) / "protocol.sha256").write_text(f"{sha256_file(pth)}  protocol.json\n")
            conf = p.run_split(frozen, "confirmation", store_root=Path(tmp) / "c",
                               protocol_path=pth)
            self.assertEqual(conf["result_status"], "confirmation")
            self.assertIn("gates", conf)
            self.assertEqual(set(conf["population"]["seeds"]), {5000, 5001, 5002, 5003})
            self.assertFalse(set(conf["population"]["seeds"]) & {1100, 1101, 1102, 1103})


class PopulationTests(unittest.TestCase):
    def test_fork_isolated_checkpoint_restore_and_latest_repair(self):
        from workbench.population import Population
        from workbench.learners import practice
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            pop = Population.initialize(store, "pop-test", seeds=[11, 12], config={})
            ids = pop.learner_ids()
            with pop.batch():
                fork = pop.fork(ids[0], "spaced")
            self.assertNotEqual(fork["learner_id"], ids[0])
            # Damage latest alias only: manifest snapshots remain, so open must repair it.
            backend = pop.db
            backend.save(ids[0], "latest", {"snapshot_id": "corrupt", "data": {}})
            reopened = Population.open(store, "pop-test")
            self.assertTrue(any(r["type"] == "learner_latest_recovered" for r in reopened.repairs))
            info = reopened.inspect()
            self.assertEqual(info["learners_count"], 3)
            original = reopened.state(ids[0])
            child = reopened.state(fork["learner_id"])
            self.assertEqual(reopened.lineage(ids[0])["branch"], "initial")
            self.assertEqual(reopened.lineage(fork["learner_id"])["branch"], "spaced")
            self.assertEqual(original["cost"]["practice_items"], child["cost"]["practice_items"])

    def test_manifest_tamper_is_rejected(self):
        from workbench.population import Population
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            pop = Population.initialize(store, "pop-tamper", seeds=[1], config={})
            identity = pop.population_identity
            latest = pop.db.load(identity, "latest")
            snapshot_id = latest["snapshot_id"]
            latest["data"]["seeds"] = [99]
            # Corrupt the immutable manifest snapshot itself (not only the latest alias).
            pop.db.save(identity, "snapshot:" + snapshot_id, latest)
            pop.db.save(identity, "latest", latest)
            with self.assertRaises(ValueError):
                Population.open(store, "pop-tamper")


class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.mgr = LabManager(Path(self.tmp.name) / "home")
        self.addCleanup(self.mgr.shutdown)

    def _small_frozen(self, study="LAB-1"):
        exp = self.mgr.create_experiment({
            "plugin_id": "abc-practice", "study_id": study, "title": "Lab test",
            "options": {"development_size": 4, "confirmation_size": 4,
                        "development_seed_start": 1100, "confirmation_seed_start": 5000},
        })
        self.mgr.freeze_experiment(exp["id"])
        return exp

    def test_draft_edit_then_freeze_locks_protocol(self):
        exp = self.mgr.create_experiment({
            "plugin_id": "abc-practice", "study_id": "EDIT-1", "title": "Draft",
            "options": {"development_size": 4, "confirmation_size": 4},
        })
        updated = self.mgr.update_draft(exp["id"], {"title": "Edited draft", "options": {
            "development_size": 6, "confirmation_size": 4,
            "development_seed_start": 1100, "confirmation_seed_start": 5000,
        }})
        self.assertEqual(updated["title"], "Edited draft")
        self.assertEqual(updated["draft"]["populations"]["development"]["size"], 6)
        frozen = self.mgr.freeze_experiment(exp["id"])
        self.assertTrue(frozen["frozen"])
        with self.assertRaises(WorkbenchError) as ctx:
            self.mgr.update_draft(exp["id"], {"title": "After freeze"})
        self.assertEqual(ctx.exception.code, "already_frozen")
        with self.assertRaises(WorkbenchError) as ctx:
            self.mgr.freeze_experiment(exp["id"])
        self.assertEqual(ctx.exception.code, "already_frozen")

    def test_job_lifecycle_verify_export_and_reproduce(self):
        exp = self._small_frozen("LAB-2")
        job = wait_job(self.mgr, self.mgr.create_job({"experiment_id": exp["id"], "split": "development"})["id"])
        self.assertEqual(job["status"], "completed", job.get("error"))
        self.assertTrue(job["has_results"] and job["has_report"])
        self.assertTrue(job["log_events"])
        self.assertTrue(self.mgr.verify_job(job["id"])["verified"])
        # Tamper detection on a copied job artifact.
        result_path = Path(job["job_dir"]) / "results.json"
        original = result_path.read_text(encoding="utf-8")
        result_path.write_text(original + " ", encoding="utf-8")
        self.assertFalse(self.mgr.verify_job(job["id"])["verified"])
        result_path.write_text(original, encoding="utf-8")
        self.assertTrue(self.mgr.verify_job(job["id"])["verified"])
        exported = self.mgr.export_job(job["id"])
        self.assertTrue((Path(exported["export_dir"]) / "README.md").exists())
        self.assertTrue((Path(exported["export_dir"]) / "protocol.json").exists())
        with self.assertRaises(WorkbenchError):
            self.mgr.export_job(job["id"])  # refuse overwrite
        repro = wait_job(self.mgr, self.mgr.reproduce_job(job["id"])["id"])
        self.assertEqual(repro["status"], "completed", repro.get("error"))
        self.assertTrue(repro["reproduction"]["match"])
        self.assertTrue(self.mgr.verify_job(repro["id"])["verified"])
        same = self.mgr.compare_jobs(job["id"], repro["id"])
        self.assertTrue(same["scientific_equal"])
        self.assertEqual(same["differing_sections"], [])

    def test_cancel_interrupts_and_is_recoverable_not_completed(self):
        exp = self.mgr.create_experiment({
            "plugin_id": "abc-practice", "study_id": "LAB-CANCEL", "title": "Cancel",
            "options": {"development_size": 30, "confirmation_size": 4,
                        "development_seed_start": 1100, "confirmation_seed_start": 5000},
        })
        self.mgr.freeze_experiment(exp["id"])
        job = self.mgr.create_job({"experiment_id": exp["id"], "split": "development"})
        deadline = time.time() + 10
        started = False
        while time.time() < deadline:
            events = self.mgr.job_logs(job["id"])["events"]
            if any(e.get("stage") == "simulate" and (e.get("completed") or 0) >= 1 for e in events):
                started = True
                break
            time.sleep(0.03)
        self.assertTrue(started, "worker did not start simulation")
        cancelled = self.mgr.cancel_job(job["id"])
        self.assertEqual(cancelled["status"], "interrupted")
        self.assertIn("SIGINT", cancelled["error"])
        self.assertTrue((Path(cancelled["job_dir"]) / "manifest.json").exists())
        # New run uses the same frozen protocol but never overwrites the interrupted job.
        rerun = wait_job(self.mgr, self.mgr.create_job({"experiment_id": exp["id"], "split": "development"})["id"], timeout=120)
        self.assertEqual(rerun["status"], "completed")
        self.assertNotEqual(rerun["id"], job["id"])

    def test_restart_recovery_marks_dead_worker_interrupted(self):
        exp = self._small_frozen("LAB-RECOVER")
        job_dir = self.mgr.jobs_dir / "20260101T000000Z-dead00"
        job_dir.mkdir(parents=True)
        job = {"format": "iel.workbench.job.v1", "id": job_dir.name,
               "experiment_id": exp["id"], "plugin_id": "abc-practice",
               "study_id": "LAB-RECOVER", "title": "Dead worker", "split": "development",
               "kind": "run", "reproduce_of": None, "status": "running", "pid": 999999,
               "created_at": "2026-01-01T00:00:00+00:00", "protocol_sha256": "x"}
        (job_dir / "job.json").write_text(json.dumps(job), encoding="utf-8")
        restarted = LabManager(self.mgr.home)
        recovered = restarted.recover_jobs()
        self.assertEqual(recovered, [{"job_id": job_dir.name, "status": "interrupted"}])
        inspected = restarted.inspect_job(job_dir.name)
        self.assertTrue(inspected["recovered"])
        self.assertEqual(inspected["status"], "interrupted")
        self.assertTrue((job_dir / "manifest.json").exists())

    def test_tampered_protocol_refuses_new_job(self):
        exp = self._small_frozen("LAB-TAMPER")
        protocol_path = self.mgr.experiments_dir / exp["id"] / "protocol.json"
        protocol_path.write_text(protocol_path.read_text().replace('"development_size"', '"development_size"'), encoding="utf-8")
        # Change actual content, not whitespace:
        protocol_path.write_text(protocol_path.read_text() + "\n", encoding="utf-8")
        with self.assertRaises(WorkbenchError) as ctx:
            self.mgr.create_job({"experiment_id": exp["id"], "split": "development"})
        self.assertEqual(ctx.exception.code, "protocol_tampered")


class CommittedProtocolTests(unittest.TestCase):
    """The frozen demonstration protocol and recorded results are consistent."""

    def test_protocol_freeze_and_recorded_split_artifacts(self):
        import hashlib
        base = REPO / "research" / "synthetic-abc-practice"
        protocol_path = base / "protocol.json"
        digest = hashlib.sha256(protocol_path.read_bytes()).hexdigest()
        self.assertEqual((base / "protocol.sha256").read_text().split()[0], digest)
        protocol = json.loads(protocol_path.read_text())
        p = discover_plugins().get("abc-practice")
        self.assertEqual(p.validate_protocol(protocol, require_frozen=True)["status"],
                         "frozen_before_confirmation")
        self.assertEqual(protocol["code_sha256"], p.code_hashes())
        self.assertEqual(set(protocol["code_sha256"]), set(demo.SCIENTIFIC_CODE_FILES))
        dev = json.loads((base / "dev-results.json").read_text())
        conf = json.loads((base / "confirmation-results.json").read_text())
        self.assertNotIn("gates", dev)
        self.assertEqual(dev["result_status"], "development_exploratory_not_confirmation")
        self.assertEqual(conf["result_status"], "confirmation")
        self.assertEqual(dev["population"]["seed_count"], 80)
        self.assertEqual(conf["population"]["seed_count"], 160)
        self.assertFalse(set(dev["population"]["seeds"]) & set(conf["population"]["seeds"]))
        for result in (dev, conf):
            self.assertEqual(result["protocol_file_sha256"], digest)
            self.assertEqual(result["code_sha256"], p.code_hashes())
            self.assertTrue(result["not_human_validation"])
            self.assertEqual(result["evidence_class"], "synthetic known-truth platform demonstration")
        self.assertIn("gates", conf)
        self.assertEqual(set(conf["gates"]["checks"]),
                         {"G1_truth_tolerance", "G2_primary_ci_lower_gt_zero",
                          "G3_immediate_delayed_crossover", "G4_cost_exact",
                          "G5_misspecification_detected"})
        # The recorded report states the actual gate outcome without hiding failures.
        report = (base / "report-confirmation.md").read_text()
        self.assertIn(f"**All gates passed:** `{conf['gates']['all_passed']}`", report)
        self.assertIn("not", report.lower())


class ServerTests(unittest.TestCase):
    def setUp(self):
        from workbench.server import create_server
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.mgr = LabManager(Path(self.tmp.name) / "home")
        self.addCleanup(self.mgr.shutdown)
        self.server = create_server("127.0.0.1", 0, self.mgr)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, body=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method,
                      headers={"Content-Type": "application/json"} if data is not None else {})
        try:
            with urlopen(req, timeout=10) as resp:
                raw = resp.read()
                ctype = resp.headers.get("Content-Type", "")
                return resp.status, json.loads(raw) if "json" in ctype else raw.decode()
        except Exception as exc:
            if hasattr(exc, "read"):
                raw = exc.read()
                try:
                    return exc.code, json.loads(raw)
                except Exception:
                    return exc.code, raw.decode()
            raise

    def test_browser_assets_and_offline_ui_controls(self):
        status, html = self.call("GET", "/")
        self.assertEqual(status, 200)
        for needle in ("Create experiment draft", "Freeze protocol", "Run development split",
                       "Run confirmation split", "Cancel run", "Verify integrity", "Export package",
                       "Reproduce &amp; compare", "Compare scientific content", "Live log"):
            self.assertIn(needle, html)

    def test_api_wizard_freeze_run_inspect_verify_export_compare(self):
        status, plugins = self.call("GET", "/api/plugins")
        self.assertEqual(status, 200)
        self.assertEqual([p["plugin_id"] for p in plugins["plugins"]], ["abc-practice"])
        status, exp = self.call("POST", "/api/experiments", {
            "plugin_id": "abc-practice", "study_id": "API-1", "title": "API test",
            "options": {"development_size": 4, "confirmation_size": 4,
                        "development_seed_start": 1100, "confirmation_seed_start": 5000},
        })
        self.assertEqual(status, 201)
        status, err = self.call("POST", "/api/jobs", {"experiment_id": exp["id"], "split": "confirmation"})
        self.assertEqual(status, 409)
        self.assertEqual(err["code"], "protocol_not_frozen")
        status, frozen = self.call("POST", f"/api/experiments/{exp['id']}/freeze")
        self.assertEqual(status, 200)
        self.assertTrue(frozen["frozen"])
        status, job = self.call("POST", "/api/jobs", {"experiment_id": exp["id"], "split": "development"})
        self.assertEqual(status, 202)
        deadline = time.time() + 60
        while time.time() < deadline:
            status, inspected = self.call("GET", f"/api/jobs/{job['id']}")
            if inspected["status"] not in ("queued", "running"):
                break
            time.sleep(0.1)
        self.assertEqual(inspected["status"], "completed", inspected.get("error"))
        self.assertIn("result_summary", inspected)
        status, logs = self.call("GET", f"/api/jobs/{job['id']}/logs")
        self.assertTrue(logs["events"])
        status, verified = self.call("GET", f"/api/jobs/{job['id']}/verify")
        self.assertTrue(verified["verified"], verified)
        status, exported = self.call("POST", f"/api/jobs/{job['id']}/export", {})
        self.assertEqual(status, 200)
        self.assertIn("report.md", exported["files"])
        status, file_html = self.call("GET", f"/api/jobs/{job['id']}/file?path=report.md")
        self.assertIn("Synthetic", file_html)
        status, repro = self.call("POST", f"/api/jobs/{job['id']}/reproduce", {})
        self.assertEqual(status, 202)
        deadline = time.time() + 60
        while time.time() < deadline:
            status, rjob = self.call("GET", f"/api/jobs/{repro['id']}")
            if rjob["status"] not in ("queued", "running"):
                break
            time.sleep(0.1)
        self.assertEqual(rjob["status"], "completed", rjob.get("error"))
        self.assertTrue(rjob["reproduction"]["match"])
        status, cmp = self.call("GET", f"/api/compare?a={job['id']}&b={repro['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(cmp["scientific_equal"])
        status, jobs = self.call("GET", "/api/jobs")
        self.assertEqual(len(jobs["jobs"]), 2)
        status, health = self.call("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(health["native"]["available"])


if __name__ == "__main__":
    unittest.main()
