"""Agent configuration for the genuine upstream Apprentice Learner.

This module deliberately does not reimplement Apprentice Learner.  It builds a
``ModularAgent`` from the upstream ``AL_Core`` package (pinned revision recorded
in ``APPRENTICE_LEARNER_REPORT.md``) and records the configuration needed to
reconstruct the same agent.

The original fraction-arithmetic experiments used the ``numba`` planner
(``AL_Train/examples/author_fractions.json`` and
``Student_Modeling_Examples/AIED2020/training_files/dt_pool.json``).  At the
pinned ``AL_Core`` revision the numba path is not runnable on Python 3.11:
``numbert`` calls ``inspect.getargspec`` (removed in Python 3.11) and AL_Core
sets ``numbalizer = None`` without registering state specifications.  The
``fo_planner`` is the upstream pure-Python planner and is used here instead.
This is an explicit, documented deviation, not a substitute learner.
"""

from __future__ import annotations

import copy
import random
from threading import RLock
from typing import Any, Dict

import numpy as np

DEFAULT_CONFIG: Dict[str, Any] = {
    "feature_set": ["Equals"],
    "function_set": [
        "Add",
        "Subtract",
        "Numerator_Multiply",
        "Cross_Multiply",
        "Divide",
    ],
    "planner": "fo_planner",
    "search_depth": 1,
    "when_learner": "decisiontree",
    "where_learner": "FastMostSpecific",
    "which_learner": "weighted_proportion_correct",
    "explanation_choice": "least_operations",
    "state_variablization": "whereappend",
    "numerical_epsilon": 0.0,
    # Strip geometry/identity attributes so learned rules generalise across
    # problems, matching the AIED2020 fraction configuration.
    "strip_attrs": [
        "to_left",
        "to_right",
        "above",
        "below",
        "type",
        "id",
        "offsetParent",
        "dom_class",
    ],
    "when_args": {"cross_rhs_inference": "none", "x": {"random_state": 0}},
    # ``ctat`` requires contentEditable=True; the gt-frac state representation
    # exposes ``locked`` instead.  ``stylus`` is the upstream constraint set
    # that tolerates missing contentEditable.
    "constraint_set": "stylus",
    "ret_train_expl": False,
    "should_find_neighbors": True,
}

_UPSTREAM_PLANNERS = {"fo_planner": "foplanner"}
_RNG_LOCK = RLock()


class ConfigurationError(ValueError):
    """Raised when a configuration cannot be built from upstream AL_Core."""


def normalize_config(config: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Return a deep, validated copy of ``config`` merged over defaults."""
    merged = copy.deepcopy(DEFAULT_CONFIG)
    if config:
        unknown = set(config) - set(DEFAULT_CONFIG)
        if unknown:
            raise ConfigurationError(
                "unknown Apprentice Learner config keys: %s"
                % ", ".join(sorted(unknown))
            )
        merged.update(copy.deepcopy(config))

    planner = merged["planner"]
    if planner not in _UPSTREAM_PLANNERS:
        raise ConfigurationError(
            "planner %r is not supported by this adapter; supported: %s. "
            "The upstream numba planner is not runnable on the pinned AL_Core "
            "revision with Python 3.11 (see module docstring)."
            % (planner, ", ".join(sorted(_UPSTREAM_PLANNERS)))
        )
    # The checkpoint protocol covers one audited upstream configuration.
    if merged != DEFAULT_CONFIG:
        raise ConfigurationError("only the pinned fraction configuration is supported")
    return merged


class OrderedMatches(set):
    """Stabilize upstream FastMostSpecific's otherwise hash-ordered matches."""

    def __iter__(self):
        return iter(sorted(super().__iter__()))


def build_agent(config: Dict[str, Any] | None = None):
    """Instantiate a genuine upstream ``ModularAgent`` from ``config``."""
    cfg = normalize_config(config)

    try:
        # Registers the pure-Python feature/function operators.
        import apprentice.working_memory.fo_planner_operators  # noqa: F401
        from apprentice.agents.ModularAgent import ModularAgent
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise ConfigurationError(
            "AL_Core is not installed. Install the pinned upstream revision "
            "before using the adapter (see APPRENTICE_LEARNER_REPORT.md)."
        ) from exc

    class FractionAgent(ModularAgent):
        def add_rhs(self, rhs, skill_label="DEFAULT_SKILL"):
            super().add_rhs(rhs, skill_label)
            self.where_learner.learners[rhs].tuples = OrderedMatches()

        def _with_rng(self, operation, *args, **kwargs):
            # Upstream uses process-global generators; scope their use to this
            # call so sequentially interleaved forks get independent streams.
            with _RNG_LOCK:
                python_state, numpy_state = random.getstate(), np.random.get_state()
                random.setstate(self.research_rng[0])
                np.random.set_state(self.research_rng[1])
                try:
                    return operation(*args, **kwargs)
                finally:
                    self.research_rng = random.getstate(), np.random.get_state()
                    random.setstate(python_state)
                    np.random.set_state(numpy_state)

        def request(self, *args, **kwargs):
            return self._with_rng(super().request, *args, **kwargs)

        def train(self, *args, **kwargs):
            return self._with_rng(super().train, *args, **kwargs)

    agent = FractionAgent(
        feature_set=cfg["feature_set"],
        function_set=cfg["function_set"],
        planner=cfg["planner"],
        search_depth=cfg["search_depth"],
        when_learner=cfg["when_learner"],
        where_learner=cfg["where_learner"],
        which_learner=cfg["which_learner"],
        explanation_choice=cfg["explanation_choice"],
        state_variablization=cfg["state_variablization"],
        numerical_epsilon=cfg["numerical_epsilon"],
        ret_train_expl=cfg["ret_train_expl"],
        strip_attrs=list(cfg["strip_attrs"]),
        constraint_set=cfg["constraint_set"],
        should_find_neighbors=cfg["should_find_neighbors"],
        when_args=copy.deepcopy(cfg["when_args"]),
    )
    agent.research_config = cfg
    agent.research_rng = random.getstate(), np.random.get_state()
    return agent
