"""Shared driver for IEL-011 development and confirmation runs."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

import core as c


@lru_cache(maxsize=None)
def tables(bank_name: str, robust: bool = False):
    bank = c.BANKS[bank_name]
    P = c.world_probabilities(bank)
    delta = np.array([c.world_effect(m) for m in bank])
    if robust:
        amb = c.ambiguity_models(bank)
        Pa = c.world_probabilities(amb)
        da = np.array([c.world_effect(m) for m in amb])
        P = np.vstack([P, Pa])
        delta = np.concatenate([delta, da])
        # 80% on the fitted bank, 20% on the ambiguity corners.
        prior = np.concatenate(
            [
                np.full(len(bank), 0.8 / len(bank)),
                np.full(len(amb), 0.2 / len(amb)),
            ]
        )
    else:
        prior = np.full(len(delta), 1.0 / len(delta))
    return P, delta, prior


def run_scenario(world, bank_name, methods, reps, seed, guard_min_direct, guard_z):
    out = {}
    for method in methods:
        robust = method == "robust_eig"
        P, delta, prior = tables(bank_name, robust=robust)
        result = c.simulate(
            world,
            P,
            delta,
            method,
            reps=reps,
            seed=seed,
            guard_min_direct=guard_min_direct,
            guard_z=guard_z,
            prior=prior,
        )
        out[method] = c.summarize(result, c.world_effect(world))
    return out
