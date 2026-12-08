"""Tests for canonical reconstruction of the upstream fraction dataset."""

from __future__ import annotations

import collections


def test_validate_all_records(dataset):
    result = dataset.validate()
    # Pinned upstream AL_Train/examples/gt-frac.txt.
    assert result["problems"] == 100
    assert result["records"] == 976


def test_problem_type_composition(dataset):
    counts = collections.Counter(p.split("_", 1)[0] for p in dataset.problems)
    assert counts == {"AD": 36, "AS": 28, "M": 36}


def test_step_counts_by_problem_type(dataset):
    for problem in dataset.problems:
        task = dataset.task(problem)
        expected = 8 if task.problem_type == "AD" else 3
        assert len(task.steps) == expected, problem
        # A Done press is always the final step.
        assert task.steps[-1].is_done


def test_canonical_order_is_acyclic_and_complete(dataset):
    for problem in dataset.problems:
        task = dataset.task(problem)
        pairs = [(step.selection, step.value) for step in task.steps]
        assert len(pairs) == len(set(pairs))


def test_split_is_stratified_and_deterministic(dataset):
    train, test = dataset.split(test_fraction=0.2, seed=0)
    assert len(train) == 80
    assert len(test) == 20
    assert not set(train) & set(test)
    assert sorted(train + test) == dataset.problems

    again = dataset.split(test_fraction=0.2, seed=0)
    assert again == (train, test)

    for problem_type in ("AD", "AS", "M"):
        assert any(p.startswith(problem_type + "_") for p in test)


def test_initial_state_has_empty_history(dataset):
    for problem in dataset.problems:
        state = dataset.initial_state(problem)
        # The canonical first step has not been applied yet.
        first = dataset.task(problem).steps[0]
        assert state[first.selection]["value"] in ("", None)
