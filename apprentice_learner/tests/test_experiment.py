"""Tests for the measurement protocol (not the learner)."""

from __future__ import annotations

import pytest

from apprentice_learner.config import DEFAULT_CONFIG, ConfigurationError, normalize_config
from apprentice_learner.experiment import (
    PredictedStep,
    make_sai,
    match_flags,
    run,
    summarize,
)


def test_config_rejects_numba_planner():
    with pytest.raises(ConfigurationError, match="not supported"):
        normalize_config({"planner": "numba"})


def test_config_rejects_unknown_keys():
    with pytest.raises(ConfigurationError, match="unknown"):
        normalize_config({"definitely_not_a_key": 1})


def test_config_is_copied_not_mutated():
    config = normalize_config()
    config["strip_attrs"].append("extra")
    assert "extra" not in normalize_config()["strip_attrs"]
    assert normalize_config()["planner"] == DEFAULT_CONFIG["planner"]


def test_make_sai_done_vs_text(small_dataset):
    task = small_dataset.task(small_dataset.problems[0])
    text_step = next(step for step in task.steps if not step.is_done)
    done_step = task.steps[-1]
    text = make_sai(text_step)
    done = make_sai(done_step)
    assert text.action == "UpdateTextField"
    assert text.inputs == {"value": str(text_step.value)}
    assert done.action == "PressButton"
    assert done.inputs == {"value": -1}


def test_match_flags_exact(small_dataset):
    task = small_dataset.task(small_dataset.problems[0])
    step = next(step for step in task.steps if not step.is_done)
    good = PredictedStep(step.selection, "UpdateTextField", {"value": str(step.value)}, {})
    assert match_flags(good, step) == {
        "selection": True,
        "action": True,
        "inputs": True,
        "exact": True,
    }
    bad = PredictedStep(step.selection, "UpdateTextField", {"value": "wrong"}, {})
    flags = match_flags(bad, step)
    assert flags["selection"] and flags["action"] and not flags["inputs"]
    assert not flags["exact"]


def test_summarize_shapes():
    rows = [
        {"problem": "AD_1/2+1/2", "problem_type": "AD", "opportunity": 1, "kc": "ans_num",
         "exact": 1, "selection": 1, "action": 1, "inputs": 1},
        {"problem": "AD_1/2+1/2", "problem_type": "AD", "opportunity": 2, "kc": "done",
         "exact": 0, "selection": 0, "action": 1, "inputs": 1},
    ]
    summary = summarize(rows)
    assert summary["overall"]["n"] == 2
    assert summary["overall"]["exact"] == 0.5
    assert summary["by_opportunity"]["1"]["exact"] == 1.0
    assert summary["by_problem_type"]["AD"]["n"] == 2


@pytest.mark.parametrize("teaching", ["demonstration", "feedback"])
def test_run_produces_epochs(upstream, small_dataset, teaching):
    from apprentice_learner.config import build_agent

    result = run(
        small_dataset,
        build_agent,
        normalize_config(),
        epochs=1,
        test_fraction=0.25,
        seed=0,
        log=None,
        teaching=teaching,
    )
    assert len(result.epochs) == 2  # zero-shot + one trained epoch
    assert result.epochs[0]["epoch"] == 0
    assert result.epochs[-1]["epoch"] == 1
    assert result.epochs[-1]["skills"] > 0
    assert result.epochs[-1]["train"]["overall"]["n"] > 0
    assert result.epochs[-1]["test"]["overall"]["n"] > 0
    assert result.resources["python"]
