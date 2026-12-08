"""Unit tests for the native equivalence harness that do not need the SDK.

The real SDK path is exercised by ``native_equivalence.py`` with the pinned
IdentityOS build; these tests pin the parts that must never drift: the traced
arm loop, profile selection, and model fingerprint determinism.
"""

from __future__ import annotations

import random
import unittest

from intervention_v05 import curricula, run_arm
from learner_engine import Engine, Learner
from native_equivalence import arm_events, build_profiles, event_sha


def fixture_rows():
    """Eight skills, six items each, enough events for the curriculum builder."""
    rows = []
    for skill in range(8):
        for item in range(6):
            for j in range(25):
                user = 1 + (skill * 6 + item) * 25 + j
                rows.append((user, skill, item, int((user + j) % 2 == 0), 800 + user, 0, 1))
    return rows


class ArmTraceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = Engine().fit(fixture_rows())

    def test_trace_matches_reference_run_arm(self) -> None:
        checkpoint = Learner(1234).checkpoint()
        practice = [0, 1, 2, 0, 1, 2, 0, 1]
        assess = [3, 4, 5, 3, 4, 5]
        for threshold in (2, 3, 4):
            first = Learner.restore(checkpoint)
            events, metrics = arm_events(
                self.engine, first, 0, practice, assess, threshold, 999
            )
            second = Learner.restore(checkpoint)
            events2, metrics2 = arm_events(
                self.engine, second, 0, practice, assess, threshold, 999
            )
            ref = run_arm(self.engine, checkpoint, 0, practice, assess, threshold, 999)
            self.assertEqual(metrics, ref)
            self.assertEqual(metrics, metrics2)
            self.assertEqual(events, events2)
            self.assertEqual(first.checkpoint(), second.checkpoint())
            self.assertNotEqual(first.checkpoint(), checkpoint)
            self.assertEqual(len(events), len(practice) + len(assess))

    def test_event_sha_is_order_sensitive_and_stable(self) -> None:
        a = [["practice", 0, 1, [1, 10, 0, 1]]]
        b = [["practice", 0, 2, [1, 10, 0, 1]]]
        self.assertEqual(event_sha(a), event_sha([["practice", 0, 1, [1, 10, 0, 1]]]))
        self.assertNotEqual(event_sha(a), event_sha(b))


class ProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.curriculum = curricula(fixture_rows())
        self.assertEqual(len(self.curriculum), 8)

    def test_full_population_is_1024(self) -> None:
        self.assertEqual(len(build_profiles(self.curriculum, 1024)), 1024)

    def test_small_subset_spans_all_skills(self) -> None:
        for count in (30, 100):
            profiles = build_profiles(self.curriculum, count)
            self.assertEqual(len(profiles), count)
            self.assertEqual(len({p["skill"] for p in profiles}), 8)

    def test_profiles_are_deterministic(self) -> None:
        first = build_profiles(self.curriculum, 30)
        second = build_profiles(self.curriculum, 30)
        self.assertEqual([p["seed"] for p in first], [p["seed"] for p in second])
        self.assertEqual([p["checkpoint"] for p in first], [p["checkpoint"] for p in second])


class FingerprintTests(unittest.TestCase):
    def test_identical_fits_have_identical_fingerprint(self) -> None:
        from native_identity_bridge import model_fingerprint

        a = Engine().fit(fixture_rows())
        b = Engine().fit(fixture_rows())
        self.assertEqual(model_fingerprint(a), model_fingerprint(b))

    def test_rng_state_is_captured(self) -> None:
        learner = Learner(7)
        for _ in range(5):
            learner.rng.random()
        restored = Learner.restore(learner.checkpoint())
        self.assertEqual(learner.rng.getstate(), restored.rng.getstate())
        self.assertEqual(learner.rng.random(), restored.rng.random())


if __name__ == "__main__":
    unittest.main(verbosity=2)
