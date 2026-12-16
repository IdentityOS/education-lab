"""Learner adapters available to the workbench."""
from .bkt import BKTLearner
from .iel_bank import IELBankLearner

LEARNERS = {
    "iel-bank": IELBankLearner,
    "pybkt": BKTLearner,
}


def get(name: str):
    if name not in LEARNERS:
        raise KeyError(f"unknown learner {name}; choose {sorted(LEARNERS)}")
    return LEARNERS[name]()
