"""Regression tests for the IEL-011 engine.

These lock the exact enumeration to values independently reproduced from
IEL-010, and check the statistical invariants the protocol relies on.
"""
import unittest

import numpy as np

import core as c


class EnumerationTests(unittest.TestCase):
    def test_bank_d_effects_match_iel010(self):
        # Independently reproduced from research/iel010/results.json.
        expected = [-0.181512380997, -0.182996340958, -0.070270873486, -0.072496813428]
        got = [c.world_effect(m) for m in c.BANK_D[:4]]
        np.testing.assert_allclose(got, expected, atol=1e-9)

    def test_anchor_arm_b_target(self):
        self.assertAlmostEqual(
            c.world_expected(c.BANK_D[0], c.DESIGNS[c.TARGET[1]]), 0.603995396017, places=9
        )

    def test_certificate_pairs_are_exact(self):
        pairs, _, _ = c.certificate_pairs(c.BANK_D)
        self.assertEqual(pairs, [(6, 10), (7, 11), (12, 16), (13, 17)])

    def test_probabilities_are_in_range(self):
        P = c.world_probabilities(c.BANK_M)
        self.assertTrue(np.all(P >= 0.0) and np.all(P <= 1.0))

    def test_higher_acquisition_raises_immediate_accuracy(self):
        lo = c.World(T=0.10, r=0.75, s=0.0)
        hi = c.World(T=0.35, r=0.75, s=0.0)
        d = c.DESIGNS[c.DESIGNS.index(("A", "fixed", 8, 0))]
        self.assertGreater(c.world_expected(hi, d), c.world_expected(lo, d))

    def test_b_anchor_has_zero_self_contrast(self):
        w = c.World(T=0.22, r=0.75, s=0.0)
        self.assertAlmostEqual(c.world_effect(w), 0.0, places=12)


class PosteriorTests(unittest.TestCase):
    def setUp(self):
        self.P = c.world_probabilities(c.BANK_M)
        self.delta = np.array([c.world_effect(m) for m in c.BANK_M])
        self.L = c.likelihood_matrix(self.P)
        self.H = c.entropy(self.L)

    def test_likelihood_rows_normalise(self):
        np.testing.assert_allclose(self.L.sum(-1), 1.0, atol=1e-12)

    def test_posterior_normalises(self):
        post = np.full((1, len(c.BANK_M)), 1 / len(c.BANK_M))
        new = c.posterior_update(post, self.L, 0, 8)
        self.assertAlmostEqual(float(new.sum()), 1.0, places=12)

    def test_information_is_nonnegative(self):
        post = np.full((1, len(c.BANK_M)), 1 / len(c.BANK_M))
        self.assertGreaterEqual(
            float(c.design_values(post, self.L, self.H, self.delta, "eig").min()), -1e-12
        )
        self.assertGreaterEqual(
            float(c.design_values(post, self.L, self.H, self.delta, "sign_mi").min()), -1e-12
        )

    def test_identical_models_yield_zero_information(self):
        P = np.tile(self.P[0], (2, 1))
        L = c.likelihood_matrix(P)
        H = c.entropy(L)
        post = np.full((1, 2), 0.5)
        delta = np.array([0.1, 0.1])
        np.testing.assert_allclose(
            c.design_values(post, L, H, delta, "eig"), 0.0, atol=1e-12
        )


class SimulationTests(unittest.TestCase):
    def test_guarded_respects_direct_floor(self):
        P = c.world_probabilities(c.BANK_D)
        delta = np.array([c.world_effect(m) for m in c.BANK_D])
        r = c.simulate(
            c.BANK_D[0], P, delta, "guarded", reps=20, seed=7,
            guard_min_direct=320,
        )
        self.assertTrue(np.all(r["learners"] >= 320))

    def test_guarded_abstains_with_impossible_floor(self):
        P = c.world_probabilities(c.BANK_D)
        delta = np.array([c.world_effect(m) for m in c.BANK_D])
        r = c.simulate(
            c.BANK_D[0], P, delta, "guarded", reps=20, seed=7,
            guard_min_direct=10**9,
        )
        self.assertTrue(np.all(r["decision"] == 0))

    def test_direct_detects_large_effect(self):
        P = c.world_probabilities(c.BANK_D)
        delta = np.array([c.world_effect(m) for m in c.BANK_D])
        world = c.World(T=0.36, r=0.95, s=0.6)
        r = c.simulate(world, P, delta, "direct", reps=40, seed=11)
        self.assertGreater(np.mean(r["decision"] == 1), 0.9)

    def test_audit_abstains_on_identical_arms(self):
        draws = np.zeros((1, len(c.DESIGNS), 64))
        draws[0, c.TARGET[0], :] = 8
        draws[0, c.TARGET[1], :] = 8
        res = c._audit_result(draws, 1, 64)
        self.assertEqual(res["decision"][0], 0)

    def test_audit_detects_separated_arms(self):
        draws = np.zeros((1, len(c.DESIGNS), 64))
        draws[0, c.TARGET[0], :] = 16
        draws[0, c.TARGET[1], :] = 0
        res = c._audit_result(draws, 1, 64)
        self.assertEqual(res["decision"][0], 1)


if __name__ == "__main__":
    unittest.main()
