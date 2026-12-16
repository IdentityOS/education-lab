"""Adapter for the existing IEL finite-bank learner models.

This does not invent a new learner. It exposes the bank of `World` models used
by IEL-010/011 behind the common workbench interface, including the posterior
update and the sign probability.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from .base import Prediction

REPO = Path(__file__).resolve().parents[2]
IEL011 = REPO / "research" / "iel011"
if str(IEL011) not in sys.path:
    sys.path.insert(0, str(IEL011))

import core  # noqa: E402


class IELBankLearner:
    name = "iel-bank"
    source = "research/iel011/core.py (IEL-010/011 finite-bank worlds)"
    license = "Repository license"
    scope = "Synthetic finite-state learners only. Not a model of a child."

    def __init__(self, bank: str = "D", design_index: int | None = None):
        if bank not in core.BANKS:
            raise ValueError(f"unknown bank {bank}; choose {sorted(core.BANKS)}")
        self.bank_name = bank
        self.worlds = list(core.BANKS[bank])
        self.design_index = core.TARGET[0] if design_index is None else int(design_index)
        self._post = None
        self._L = None
        self._delta = None
        self._observations = 0

    def initialize(self, seed: int = 0, **kwargs) -> None:
        self._post = np.full((1, len(self.worlds)), 1.0 / len(self.worlds))
        probs = np.array(
            [[core.world_expected(w, d) for d in core.DESIGNS] for w in self.worlds]
        )
        self._L = core.likelihood_matrix(probs)
        self._delta = np.array([core.world_effect(w) for w in self.worlds])
        self._observations = 0
        self._seed = seed

    def observe(self, event: dict) -> None:
        if self._post is None:
            self.initialize()
        design = int(event.get("design_index", self.design_index))
        count = int(event["count"])
        self._post = core.posterior_update(self._post, self._L, design, count)
        self._observations += 1

    def predict(self, context: dict) -> Prediction:
        if self._post is None:
            self.initialize()
        design = int(context.get("design_index", self.design_index))
        probs = np.array([core.world_expected(w, core.DESIGNS[design]) for w in self.worlds])
        mean = float(np.sum(self._post[0] * probs))
        sign_mass = float(self._post[0][self._delta > 0].sum())
        return Prediction(
            probability=mean,
            uncertainty={"positive_sign_mass": sign_mass, "posterior_entropy": float(
                -np.sum(self._post[0] * np.log(np.maximum(self._post[0], 1e-300)))
            )},
            label="positive" if sign_mass > 0.5 else "negative",
        )

    def state(self) -> dict:
        if self._post is None:
            return {"initialized": False}
        return {
            "initialized": True,
            "bank": self.bank_name,
            "observations": self._observations,
            "posterior": self._post[0].tolist(),
        }

    def metadata(self) -> dict:
        return {
            "name": self.name,
            "source": self.source,
            "license": self.license,
            "scope": self.scope,
            "bank": self.bank_name,
            "n_models": len(self.worlds),
            "external": False,
        }
