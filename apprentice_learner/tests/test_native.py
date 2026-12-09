"""Tests for native IdentityOS-backed Apprentice Learner stores.

The store is synthetic-only and versioned.  These tests use the pinned
IdentityOS SDK when it is importable; otherwise they skip.
"""

from __future__ import annotations

import copy
import json
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest

from apprentice_learner.checkpoint import checkpoint
from apprentice_learner.experiment import evaluate_task, train_task

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def heldout(dataset, small_dataset):
    return next(p for p in dataset.problems if p not in small_dataset.problems)


def _sdk_available() -> bool:
    try:
        import identityos  # noqa: F401
        import runtime.persistence  # noqa: F401
    except Exception:
        return False
    return True


pytestmark = pytest.mark.skipif(
    not _sdk_available(), reason="pinned IdentityOS SDK is not importable"
)


@pytest.fixture()
def population(tmp_path):
    from apprentice_learner.native import ApprenticeIdentityPopulation

    return ApprenticeIdentityPopulation(tmp_path / "store", create=True)


def _signature(agent, dataset, problems):
    return [evaluate_task(agent, dataset.task(problem)) for problem in problems]


def _assert_same_predictions(left, right, dataset, problems):
    assert _signature(left, dataset, problems) == _signature(right, dataset, problems)


def test_create_commit_load_roundtrip(upstream, dataset, small_dataset, population, heldout):
    identity = population.create()
    assert identity.startswith("al-")
    agent = population.load(identity)
    assert agent.rhs_list == []
    for problem in small_dataset.problems:
        train_task(agent, small_dataset.task(problem))
    committed = population.commit(identity, agent)
    assert committed["schema"]
    restored = population.load(identity)
    assert len(restored.rhs_list) == len(agent.rhs_list)
    _assert_same_predictions(agent, restored, dataset, small_dataset.problems + [heldout])


def test_checkpoint_of_returns_raw_checkpoint(upstream, dataset, small_dataset, population):
    identity = population.create()
    agent = population.load(identity)
    train_task(agent, small_dataset.task(small_dataset.problems[0]))
    population.commit(identity, agent)
    raw = population.checkpoint_of(identity)
    assert raw == checkpoint(agent)
    assert raw["schema"].startswith("iel.apprentice_learner.checkpoint/")


def test_fork_shares_prefix_then_diverges(upstream, dataset, small_dataset, population, heldout):
    identity = population.create()
    agent = population.load(identity)
    for problem in small_dataset.problems:
        train_task(agent, small_dataset.task(problem))
    population.commit(identity, agent)

    first = population.fork(identity)
    second = population.fork(identity)
    left = population.load(first)
    right = population.load(second)
    assert first != second
    comparison = small_dataset.problems + [heldout]
    _assert_same_predictions(left, right, dataset, comparison)

    # Train and commit one fork; the other must remain bit-identical.
    before = population.checkpoint_of(second)
    train_task(left, dataset.task(heldout))
    train_task(right, dataset.task(heldout))
    assert checkpoint(left) == checkpoint(right)
    population.commit(first, left)
    assert population.checkpoint_of(second) == before
    assert population.checkpoint_of(identity) == before
    assert population.checkpoint_of(first) != before
    _assert_same_predictions(population.load(first), left, dataset, comparison)


def test_stale_commit_rejected(upstream, dataset, small_dataset, population, heldout):
    from apprentice_learner.native import StaleCheckpointError

    identity = population.create()
    agent = population.load(identity)
    for problem in small_dataset.problems:
        train_task(agent, small_dataset.task(problem))
    population.commit(identity, agent)
    stale = population.checkpoint_of(identity)

    current = population.load(identity)
    train_task(current, dataset.task(heldout))
    population.commit(identity, current)

    with pytest.raises(StaleCheckpointError, match="stale"):
        population.commit(identity, agent, expected_checkpoint=stale)
    # The stale rejection must preserve the committed state.
    assert population.checkpoint_of(identity) != stale


def test_commit_with_current_checkpoint_succeeds(
    upstream, dataset, small_dataset, population, heldout
):
    identity = population.create()
    agent = population.load(identity)
    for problem in small_dataset.problems:
        train_task(agent, small_dataset.task(problem))
    population.commit(identity, agent)
    current = population.checkpoint_of(identity)

    changed = population.load(identity)
    train_task(changed, dataset.task(heldout))
    population.commit(identity, changed, expected_checkpoint=current)
    assert population.checkpoint_of(identity) == checkpoint(changed)


def test_concurrent_stale_writer_rejected(upstream, population):
    from apprentice_learner.native import ApprenticeIdentityPopulation, StaleCheckpointError

    identity = population.create()
    original = population.checkpoint_of(identity)
    writers_ready = Barrier(2, timeout=30)

    def commit(seed):
        store = ApprenticeIdentityPopulation(population.root)
        candidate = store.load(identity)
        candidate.research_rng = random.Random(seed).getstate(), candidate.research_rng[1]
        writers_ready.wait()
        try:
            return store.commit(identity, candidate, expected_checkpoint=original)
        except StaleCheckpointError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        winners = [result for result in pool.map(commit, (1, 2)) if result is not None]

    assert winners == [population.checkpoint_of(identity)]


def test_store_marker_required(tmp_path):
    from apprentice_learner.native import ApprenticeIdentityPopulation, NativeStoreError

    (tmp_path / "not-a-store").mkdir()
    with pytest.raises(NativeStoreError, match="dedicated"):
        ApprenticeIdentityPopulation(tmp_path / "not-a-store")


def test_new_store_must_be_empty(tmp_path):
    from apprentice_learner.native import ApprenticeIdentityPopulation, NativeStoreError

    root = tmp_path / "store"
    root.mkdir()
    (root / "leftover").write_text("x", encoding="utf-8")
    with pytest.raises(NativeStoreError, match="empty"):
        ApprenticeIdentityPopulation(root, create=True)


def test_invalid_identity_id_rejected(population):
    from apprentice_learner.native import NativeStoreError

    with pytest.raises(NativeStoreError, match="synthetic"):
        population.load("not-an-id")


def test_envelope_pin_mismatch_rejected(upstream, population):
    from apprentice_learner.native import NativeStoreError

    identity = population.create()
    from apprentice_learner.native import NAMESPACE, digest

    envelope = population._backend.load(identity, NAMESPACE)
    envelope["identityos_pin"] = "0" * 40
    # Re-sign so only the revision check can fail.
    body = {k: v for k, v in envelope.items() if k != "envelope_sha256"}
    envelope["envelope_sha256"] = digest(body)
    population._backend.save(identity, NAMESPACE, envelope)
    with pytest.raises(NativeStoreError, match="different IdentityOS revision"):
        population.read(identity)


FRESH_RESTORE = r"""
import copy, json, sys
from apprentice_learner.checkpoint import checkpoint
from apprentice_learner.experiment import train_task
from apprentice_learner.native import ApprenticeIdentityPopulation
from apprentice_learner.dataset import FractionDataset
store, identity, dataset_path, problems, heldout = sys.argv[1:]
ds = FractionDataset.load(dataset_path)
pop = ApprenticeIdentityPopulation(store)
agent = pop.load(identity)
out = []
for problem in json.loads(problems):
    task = ds.task(problem)
    for state, step in zip(task.states, task.steps, strict=True):
        response = agent.request(copy.deepcopy(state)) or {}
        out.append([problem, step.selection, response.get("selection"), response.get("action"), response.get("inputs")])
train_task(agent, ds.task(heldout))
print(json.dumps([out, checkpoint(agent)]))
"""


def test_fresh_interpreter_restores_predictions(
    upstream, dataset, dataset_path, small_dataset, population, heldout
):
    identity = population.create()
    from apprentice_learner.config import build_agent

    agent = build_agent()
    assert checkpoint(agent) == population.checkpoint_of(identity)
    for problem in small_dataset.problems:
        evaluate_task(agent, small_dataset.task(problem), teaching="feedback")
    assert any(
        {-1, 1}.issubset(sublearner.y)
        for sublearner in agent.when_learner.sub_learners.values()
    ), "the restart test must cover a classifier trained on feedback"
    population.commit(identity, agent)

    comparison = list(small_dataset.problems)
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join(
        [str(REPO_ROOT), environment.get("PYTHONPATH", "")]
    )
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            FRESH_RESTORE,
            str(population.root),
            identity,
            str(dataset_path),
            json.dumps(comparison),
            heldout,
        ],
        capture_output=True,
        text=True,
        env=environment,
        timeout=600,
    )
    assert completed.returncode == 0, completed.stderr
    fresh, continued = json.loads(completed.stdout.strip().splitlines()[-1])

    local = []
    for problem in comparison:
        task = dataset.task(problem)
        for state, step in zip(task.states, task.steps, strict=True):
            response = agent.request(copy.deepcopy(state)) or {}
            local.append(
                [
                    problem,
                    step.selection,
                    response.get("selection"),
                    response.get("action"),
                    response.get("inputs"),
                ]
            )
    assert fresh == local
    train_task(agent, dataset.task(heldout))
    expected = checkpoint(agent)
    differing = [key for key in expected if continued[key] != expected[key]]
    assert not differing, f"differing checkpoint sections: {differing}"
