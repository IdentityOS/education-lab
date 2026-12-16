"""Learner adapters available to the workbench.

Adapters are imported lazily so lightweight synthetic population modules can use
``workbench.learners.practice`` without requiring optional numerical stacks.
"""
from __future__ import annotations

from collections.abc import Mapping


class _LearnerRegistry(Mapping):
    _classes = {
        "iel-bank": (".iel_bank", "IELBankLearner"),
        "pybkt": (".bkt", "BKTLearner"),
    }

    def __getitem__(self, name: str):
        if name not in self._classes:
            raise KeyError(name)
        module_name, class_name = self._classes[name]
        from importlib import import_module

        module = import_module(module_name, __name__)
        return getattr(module, class_name)

    def __iter__(self):
        return iter(self._classes)

    def __len__(self):
        return len(self._classes)


LEARNERS = _LearnerRegistry()


def get(name: str):
    if name not in LEARNERS:
        raise KeyError(f"unknown learner {name}; choose {sorted(LEARNERS)}")
    return LEARNERS[name]()
