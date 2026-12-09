"""Synthetic-only adapter contract tests; no upstream tutor or human data."""
import copy
import json

import pytest

from apprentice_learner.checkpoint import IncompatibleCheckpointError, loads
from apprentice_learner.dataset import DatasetError, FractionDataset, Step
from apprentice_learner.experiment import PredictedStep, match_flags
from apprentice_learner.native import NativeStoreError, valid_identity_id


def synthetic_records():
    problem = "AS_synthetic_1"
    return [
        {"problem": problem, "state": {"ans_num": {"value": ""}, "done": {"value": ""}},
         "hist": [], "sais": [{"selection": "ans_num", "inputs": {"value": "2"}}]},
        {"problem": problem, "state": {"ans_num": {"value": "2"}, "done": {"value": ""}},
         "hist": [["ans_num", "2"]], "sais": [{"selection": "done", "inputs": {"value": -1}}]},
    ]


def test_synthetic_graph_reconstruction(tmp_path):
    path = tmp_path / "synthetic.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in synthetic_records()), encoding="utf-8")
    ds = FractionDataset.load(path)
    assert ds.validate() == {"problems": 1, "records": 2}
    task = ds.task(ds.problems[0])
    assert task.steps == (Step("ans_num", "2"), Step("done", -1))
    assert task.initial_state["ans_num"]["value"] == ""
    assert task.states[1]["ans_num"]["value"] == "2"


def test_synthetic_conflicting_prefix_rejected():
    records = synthetic_records()
    conflict = copy.deepcopy(records[0])
    conflict["state"]["ans_num"]["value"] = "different"
    ds = FractionDataset(records + [conflict])
    with pytest.raises(DatasetError, match="conflicting states"):
        ds.task(ds.problems[0])


def test_synthetic_action_scoring():
    step = Step("ans_num", "2")
    assert match_flags(PredictedStep("ans_num", "UpdateTextField", {"value": 2}, {}), step)["exact"]
    assert not match_flags(PredictedStep("ans_num", "UpdateTextField", {"value": 3}, {}), step)["exact"]


def test_invalid_checkpoint_schema_fails_before_upstream_restore():
    with pytest.raises(IncompatibleCheckpointError, match="unsupported checkpoint schema"):
        loads({"schema": "unsupported"})


def test_identity_namespace_rejects_nonresearch_id():
    assert valid_identity_id("al-" + "a" * 32) == "al-" + "a" * 32
    with pytest.raises(NativeStoreError, match="synthetic"):
        valid_identity_id("aster")
