"""Shared fixtures for the Apprentice Learner adapter tests.

The upstream fraction dataset is research data and is not vendored.  Set
``AL_FRACTION_GT`` to a local ``AL_Train/examples/gt-frac.txt`` to run the
data-dependent tests.  Tests that need the upstream package are skipped when
``AL_Core`` is not importable.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest


def _dataset_path() -> Path | None:
    env = os.environ.get("AL_FRACTION_GT")
    if env:
        candidate = Path(env)
        return candidate if candidate.is_file() else None
    return None


def upstream_available() -> bool:
    return importlib.util.find_spec("apprentice") is not None


@pytest.fixture(scope="session")
def dataset_path() -> Path:
    path = _dataset_path()
    if path is None:
        pytest.skip("set AL_FRACTION_GT to an upstream gt-frac.txt to run this test")
    return path


@pytest.fixture(scope="session")
def dataset(dataset_path):
    from apprentice_learner.dataset import FractionDataset

    return FractionDataset.load(dataset_path)


@pytest.fixture(scope="session")
def upstream():
    if not upstream_available():
        pytest.skip("pinned upstream AL_Core is not installed")
    return True


@pytest.fixture(scope="session")
def small_dataset(dataset):
    """A six-problem, three-type dataset suitable for checkpoint tests."""
    from apprentice_learner.dataset import FractionDataset

    chosen = [
        problem
        for kind in dataset.problem_types()
        for problem in [p for p in dataset.problems if p.startswith(kind + "_")][:2]
    ]
    records = [record for problem in chosen for record in dataset.records_for(problem)]
    return FractionDataset(records)
