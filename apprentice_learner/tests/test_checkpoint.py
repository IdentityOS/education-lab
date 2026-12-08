"""Tests for safe, versioned Apprentice Learner checkpoints.

These tests exercise the *upstream* agent built by ``build_agent``; the adapter
only serialises and restores it.  A faithful checkpoint must reproduce the exact
``request`` output for every canonical state of every problem, not just the
training set.
"""

from __future__ import annotations

import copy
import json
import random

import numpy as np
import pytest

from apprentice_learner.checkpoint import (
    IncompatibleCheckpointError,
    UnsupportedCheckpointError,
    checkpoint,
    dumps,
    loads,
)
from apprentice_learner.config import build_agent
from apprentice_learner.experiment import train_task


def _response(agent, state):
    response = agent.request(copy.deepcopy(state)) or {}
    return {
        key: response.get(key)
        for key in ("selection", "action", "inputs", "skill_label")
    }


def _assert_equivalent(left, right, dataset):
    """Compare agent predictions at the 480 canonical states."""
    for problem in dataset.problems:
        task = dataset.task(problem)
        for state in task.states:
            assert _response(left, state) == _response(right, state), problem


@pytest.fixture()
def trained_agent(upstream, dataset):
    agent = build_agent()
    for problem in dataset.problems[:6]:
        train_task(agent, dataset.task(problem))
    assert agent.rhs_list, "upstream agent learned no rules"
    return agent


def test_roundtrip_preserves_predictions(trained_agent, dataset):
    serialised = dumps(trained_agent)
    restored = loads(serialised)
    assert len(restored.rhs_list) == len(trained_agent.rhs_list)
    assert restored.rhs_counter == trained_agent.rhs_counter
    _assert_equivalent(trained_agent, restored, dataset)


def test_roundtrip_via_json_dict(trained_agent, dataset):
    payload = json.loads(json.dumps(checkpoint(trained_agent)))
    restored = loads(payload)
    _assert_equivalent(trained_agent, restored, dataset)


def test_rule_ids_and_labels_preserved(trained_agent):
    restored = loads(dumps(trained_agent))
    left = [(int(r._id_num), r.label) for r in trained_agent.rhs_list]
    right = [(int(r._id_num), r.label) for r in restored.rhs_list]
    assert left == right


def test_training_history_is_captured(trained_agent):
    restored = loads(dumps(trained_agent))
    for original, copy_rhs in zip(trained_agent.rhs_list, restored.rhs_list):
        original_when = trained_agent.when_learner.sub_learners[original]
        restored_when = restored.when_learner.sub_learners[copy_rhs]
        assert len(original_when.X) == len(restored_when.X) > 0
        assert list(original_when.y) == list(restored_when.y)


def test_rng_state_is_restored_without_mutating_ambient_generators(upstream):
    random.seed(1234)
    np.random.seed(1234)
    # Advance both generators before checkpointing.
    for _ in range(5):
        random.random()
        np.random.random()
    agent = build_agent()
    payload = checkpoint(agent)
    expected_python = random.getstate()
    expected_numpy = np.random.get_state()
    # Advance past the checkpoint.
    random.random()
    np.random.random()
    ambient = random.getstate()
    restored = loads(payload)
    assert random.getstate() == ambient
    assert restored.research_rng[0] == expected_python
    restored_numpy = restored.research_rng[1]
    assert restored_numpy[0] == expected_numpy[0]
    assert np.array_equal(restored_numpy[1], expected_numpy[1])
    assert restored_numpy[2:] == expected_numpy[2:]


def test_schema_mismatch_rejected(trained_agent):
    payload = checkpoint(trained_agent)
    payload["schema"] = "iel.apprentice_learner.checkpoint/999"
    with pytest.raises(IncompatibleCheckpointError, match="unsupported checkpoint schema"):
        loads(payload)


def test_kind_mismatch_rejected(trained_agent):
    payload = checkpoint(trained_agent)
    payload["kind"] = "something_else"
    payload.pop("checksum")
    payload["checksum"] = _recompute(payload)
    with pytest.raises(IncompatibleCheckpointError, match="not an Apprentice Learner agent"):
        loads(payload)


def test_checksum_tampering_rejected(trained_agent):
    payload = checkpoint(trained_agent)
    payload["rhs"][0]["label"] = "tampered"
    with pytest.raises(IncompatibleCheckpointError, match="checksum mismatch"):
        loads(payload)


def test_config_mismatch_rejected(trained_agent):
    payload = checkpoint(trained_agent)
    payload["config"]["when_learner"]["type"] = "unsupported-type"
    payload["checksum"] = _recompute(payload)
    with pytest.raises(IncompatibleCheckpointError, match="when-learner configuration differs"):
        loads(payload)


def test_invalid_json_rejected():
    with pytest.raises(IncompatibleCheckpointError, match="not valid JSON"):
        loads("{not json")


def test_unsupported_where_learner_rejected(trained_agent):
    payload = checkpoint(trained_agent)
    payload["rhs"][0]["where"]["kind"] = "VersionSpace"
    payload["checksum"] = _recompute(payload)
    with pytest.raises(UnsupportedCheckpointError, match="unsupported where-learner"):
        loads(payload)


def test_unsupported_when_learner_rejected(trained_agent):
    payload = checkpoint(trained_agent)
    payload["rhs"][0]["when"]["kind"] = "MysteryClassifier"
    payload["checksum"] = _recompute(payload)
    with pytest.raises(UnsupportedCheckpointError, match="unsupported when-learner"):
        loads(payload)


def _recompute(payload):
    from apprentice_learner.checkpoint import _digest

    return _digest(payload)
