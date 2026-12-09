"""Training and evaluation driver for the genuine upstream Apprentice Learner.

The functions here do not implement learning.  They drive upstream
``ModularAgent.train`` with demonstrations and measure upstream
``ModularAgent.request`` predictions.  Keeping the driver separate makes the
difference between *upstream behaviour* and *our measurement protocol* explicit.
"""

from __future__ import annotations

import collections
import copy
import json
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

from .dataset import FractionDataset, FractionTask, Step

# Upstream action convention for the fraction tutor's Done button.
DONE_ACTION = "PressButton"
DONE_INPUTS = {"value": -1}
TEXT_ACTION = "UpdateTextField"


def make_sai(step: Step):
    """Build an upstream ``Sai`` for a canonical demonstration step."""
    from apprentice.working_memory.representation import Sai

    if step.is_done:
        return Sai(selection=step.selection, action=DONE_ACTION, inputs=dict(DONE_INPUTS))
    return Sai(
        selection=step.selection,
        action=TEXT_ACTION,
        inputs={"value": str(step.value)},
    )


@dataclass
class PredictedStep:
    selection: Optional[str]
    action: Optional[str]
    inputs: Optional[dict]
    raw: dict


def predict(agent: Any, state: Dict[str, Dict[str, Any]]) -> PredictedStep:
    response = agent.request(copy.deepcopy(state)) or {}
    return PredictedStep(
        selection=response.get("selection"),
        action=response.get("action"),
        inputs=response.get("inputs"),
        raw=response,
    )


def _inputs_equal(left: Optional[dict], right: Optional[dict]) -> bool:
    if left is None or right is None:
        return left is right
    if set(left) != set(right):
        return False
    return all(str(left[key]) == str(right[key]) for key in left)


def match_flags(prediction: PredictedStep, step: Step) -> Dict[str, bool]:
    expected_action = DONE_ACTION if step.is_done else TEXT_ACTION
    expected_inputs = DONE_INPUTS if step.is_done else {"value": str(step.value)}
    selection = prediction.selection == step.selection
    action = prediction.action == expected_action
    inputs = _inputs_equal(prediction.inputs, expected_inputs)
    return {
        "selection": selection,
        "action": action,
        "inputs": inputs,
        "exact": bool(selection and action and inputs),
    }


def train_task(agent: Any, task: FractionTask, quiet: bool = True) -> int:
    """Demonstrate a task to the agent.  Returns the number of steps."""
    steps = 0
    for state, step in zip(task.states, task.steps, strict=True):
        sai = make_sai(step)
        if quiet:
            _quiet(agent.train, copy.deepcopy(state), sai=sai, reward=1)
        else:
            agent.train(copy.deepcopy(state), sai=sai, reward=1)
        steps += 1
    return steps


def evaluate_task(agent: Any, task: FractionTask, *, teaching=None) -> List[dict]:
    """First-attempt evaluation of every opportunity in ``task``."""
    rows: List[dict] = []
    for opportunity, (state, step, alternatives) in enumerate(
        zip(task.states, task.steps, task.alternatives, strict=True), 1
    ):
        prediction = _quiet(predict, agent, state)
        flags = match_flags(prediction, step)
        accepted = any(match_flags(prediction, alternative)["exact"] for alternative in alternatives)
        if flags["exact"]:
            category = "canonical"
        elif accepted:
            category = "valid_alternative"
        elif not prediction.raw:
            category = "no_proposal"
        elif not flags["selection"]:
            category = "wrong_selection"
        elif not flags["action"]:
            category = "wrong_action"
        else:
            category = "wrong_input"
        rows.append(
            {
                "problem": task.problem,
                "problem_type": task.problem_type,
                "opportunity": opportunity,
                "kc": step.selection,
                "accepted": int(accepted),
                "category": category,
                **{key: int(value) for key, value in flags.items()},
            }
        )
        if teaching == "feedback" and prediction.raw:
            from apprentice.working_memory.representation import Sai

            _quiet(
                agent.train, copy.deepcopy(state),
                sai=Sai(prediction.selection, prediction.action, prediction.inputs),
                rhs_id=prediction.raw["rhs_id"],
                mapping=agent.prev_skill_app.mapping, reward=1 if accepted else -1,
            )
        if teaching == "demonstration" or (teaching == "feedback" and not flags["exact"]):
            _quiet(agent.train, copy.deepcopy(state), sai=make_sai(step), reward=1)
    return rows


def _quiet(fn: Callable, *args, **kwargs):
    import contextlib
    import io

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        return fn(*args, **kwargs)


def summarize(rows: Sequence[dict]) -> dict:
    """Aggregate per-opportunity rows into learning-curve style summaries."""
    if not rows:
        return {"n": 0}
    metric_names = ("exact", "accepted", "selection", "action", "inputs")

    def aggregate(subset: Sequence[dict]) -> dict:
        return {
            "n": len(subset),
            **{
                name: sum(row.get(name, row["exact"]) for row in subset) / len(subset)
                for name in metric_names
            },
            "categories": dict(collections.Counter(row.get("category") for row in subset if "category" in row)),
        }

    by_opportunity: Dict[int, List[dict]] = collections.defaultdict(list)
    by_kc: Dict[str, List[dict]] = collections.defaultdict(list)
    by_problem_type: Dict[str, List[dict]] = collections.defaultdict(list)
    for row in rows:
        by_opportunity[row["opportunity"]].append(row)
        by_kc[row["kc"]].append(row)
        by_problem_type[row["problem_type"]].append(row)

    return {
        "overall": aggregate(rows),
        "by_opportunity": {
            str(k): aggregate(v) for k, v in sorted(by_opportunity.items())
        },
        "by_kc": {k: aggregate(v) for k, v in sorted(by_kc.items())},
        "by_problem_type": {
            k: aggregate(v) for k, v in sorted(by_problem_type.items())
        },
    }


@dataclass
class RunResult:
    config: Dict[str, Any]
    split: Dict[str, int]
    epochs: List[dict] = field(default_factory=list)
    resources: Dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict:
        return {
            "config": self.config,
            "split": self.split,
            "epochs": self.epochs,
            "resources": self.resources,
        }


def run(
    dataset: FractionDataset,
    build_agent: Callable[[], Any],
    config: Dict[str, Any],
    epochs: int = 2,
    test_fraction: float = 0.2,
    seed: int = 0,
    log: Optional[Callable[[str], None]] = print,
    teaching: str = "demonstration",
    train_limit: int | None = None,
) -> RunResult:
    """Train ``epochs`` passes over the training split and evaluate held-out."""
    train_problems, test_problems = dataset.split(
        test_fraction=test_fraction, seed=seed
    )
    if teaching not in {"demonstration", "feedback"}:
        raise ValueError("unknown teaching protocol")
    if train_limit is not None:
        train_problems = random.Random(seed).sample(train_problems, train_limit)
    random.seed(seed)
    np.random.seed(seed)
    train_tasks = [dataset.task(p) for p in train_problems]
    test_tasks = [dataset.task(p) for p in test_problems]
    agent = build_agent()
    started = time.time()
    result = RunResult(
        config={**copy.deepcopy(config), "seed": seed, "teaching": teaching},
        split={"train": len(train_problems), "test": len(test_problems)},
    )

    # Zero-shot baseline before any demonstrations.
    baseline = summarize(
        [row for task in test_tasks for row in evaluate_task(agent, task)]
    )
    result.epochs.append({"epoch": 0, "test": baseline})
    if log:
        log("epoch 0 test %s" % baseline["overall"])

    for epoch in range(1, epochs + 1):
        order = list(range(len(train_tasks)))
        random.Random(seed + epoch).shuffle(order)
        online = []
        for index in order:
            online.extend(evaluate_task(agent, train_tasks[index], teaching=teaching))
        train_rows = [row for task in train_tasks for row in evaluate_task(agent, task)]
        test_rows = [row for task in test_tasks for row in evaluate_task(agent, task)]
        entry = {
            "epoch": epoch,
            "training_opportunities": len(online),
            "skills": len(agent.rhs_list),
            "train": summarize(train_rows),
            "test": summarize(test_rows),
            "online": summarize(online),
            "online_by_kc_exposure": learning_curves(online),
            "elapsed_sec": time.time() - started,
        }
        result.epochs.append(entry)
        if log:
            log(
                "epoch %d train %s test %s skills %d elapsed %.1fs"
                % (
                    epoch,
                    entry["train"]["overall"],
                    entry["test"]["overall"],
                    entry["skills"],
                    entry["elapsed_sec"],
                )
            )

    import resource
    import sys

    result.resources = {
        "wall_sec": time.time() - started,
        "maxrss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "python": sys.version.split()[0],
    }
    return result


def write_json(result: RunResult, path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(result.to_json(), handle, indent=1, sort_keys=True)


def learning_curves(rows):
    """Per-condition, per-field cumulative exposure in this one agent."""
    by_kc = collections.defaultdict(list)
    for row in rows:
        by_kc[f"{row['problem_type']}:{row['kc']}"].append(row["accepted"])
    return {
        key: {
            "first_attempt": observations,
            "first_4_of_5": next(
                (i for i in range(5, len(observations) + 1) if sum(observations[i-5:i]) >= 4),
                None,
            ),
        }
        for key, observations in sorted(by_kc.items())
    }
