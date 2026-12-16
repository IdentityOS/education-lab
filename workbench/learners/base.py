"""Common learner-model interface.

The interface is deliberately small. It separates the learner's state and
prediction from the experiment runner, so synthetic IEL banks, external
knowledge-tracing models and simple baselines can be compared on the same task
only when the task is appropriate for them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class Prediction:
    probability: float
    uncertainty: dict[str, Any] = field(default_factory=dict)
    label: str = ""


class LearnerAdapter(Protocol):
    name: str
    source: str
    license: str
    scope: str

    def initialize(self, seed: int = 0, **kwargs) -> None: ...

    def observe(self, event: dict) -> None: ...

    def predict(self, context: dict) -> Prediction: ...

    def state(self) -> dict: ...

    def metadata(self) -> dict: ...


class MissingDependency(RuntimeError):
    pass


class ExperimentSession:
    """Minimal environment/assignment/observation loop around a learner."""

    def __init__(self, learner: LearnerAdapter, seed: int = 0):
        self.learner = learner
        self.learner.initialize(seed=seed)
        self.history: list[dict] = []

    def assign(self, intervention: str, context: dict | None = None) -> dict:
        assignment = {"intervention": intervention, "context": context or {}}
        self.history.append({"type": "assignment", **assignment})
        return assignment

    def observe(self, event: dict) -> None:
        self.learner.observe(event)
        self.history.append({"type": "observation", **event})

    def predict(self, context: dict) -> Prediction:
        return self.learner.predict(context)

    def state(self) -> dict:
        return self.learner.state()

    def metadata(self) -> dict:
        return self.learner.metadata()
