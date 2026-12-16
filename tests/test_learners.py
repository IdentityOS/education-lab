"""Tests for the common learner interface and its adapters."""
from __future__ import annotations

import importlib.util
import unittest

from workbench.learners import LEARNERS, get
from workbench.learners.base import ExperimentSession, Prediction


class IELBankTests(unittest.TestCase):
    def test_registry_exposes_adapters_with_metadata(self):
        self.assertIn("iel-bank", LEARNERS)
        meta = get("iel-bank").metadata()
        for field in ("name", "source", "license", "scope"):
            self.assertTrue(meta[field])
        self.assertIn("child", meta["scope"].lower())

    def test_unknown_learner_is_rejected(self):
        with self.assertRaises(KeyError):
            get("not-a-learner")

    def test_predict_observe_roundtrip(self):
        learner = get("iel-bank")
        learner.initialize(seed=7)
        before = learner.predict({"design_index": 0})
        self.assertIsInstance(before, Prediction)
        self.assertTrue(0.0 <= before.probability <= 1.0)
        self.assertIn("positive_sign_mass", before.uncertainty)
        learner.observe({"design_index": 0, "count": 16})
        learner.observe({"design_index": 1, "count": 0})
        after = learner.predict({"design_index": 0})
        self.assertEqual(learner.state()["observations"], 2)
        self.assertNotAlmostEqual(before.probability, after.probability)

    def test_initialization_is_reproducible(self):
        a, b = get("iel-bank"), get("iel-bank")
        a.initialize(seed=1)
        b.initialize(seed=1)
        self.assertEqual(a.state(), b.state())
        self.assertEqual(a.predict({"design_index": 2}).probability,
                         b.predict({"design_index": 2}).probability)

    def test_session_records_assignment_and_observation(self):
        session = ExperimentSession(get("iel-bank"), seed=3)
        session.assign("adaptive", {"item": "fraction"})
        session.observe({"design_index": 0, "count": 4})
        self.assertEqual([h["type"] for h in session.history], ["assignment", "observation"])
        self.assertTrue(session.metadata()["name"])


@unittest.skipUnless(
    importlib.util.find_spec("pyBKT") and importlib.util.find_spec("pandas"),
    "pyBKT/pandas not installed (optional external integration)",
)
class ExternalBKTTests(unittest.TestCase):
    def test_real_external_learner_executes(self):
        learner = get("pybkt")
        learner.initialize(seed=2026)
        result = learner.evaluate()
        self.assertGreater(result["n_heldout"], 50)
        self.assertTrue(0.0 <= result["accuracy"] <= 1.0)
        self.assertTrue(0.0 <= result["brier"] <= 1.0)
        self.assertTrue(learner.metadata()["external"])
        self.assertEqual(learner.metadata()["license"], "MIT")


if __name__ == "__main__":
    unittest.main()
