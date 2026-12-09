"""Genuine TutorGym closed-loop fraction benchmark; invented tasks only."""
from __future__ import annotations

import argparse
import collections
import contextlib
import copy
import io
import json
import random
import sys
import tempfile
from pathlib import Path

# Running this script directly from the repository must find the AL adapter.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

PIN = "772f5cdca5dd9b583696af10043de7ee8cdcd23e"
# Prespecified and disjoint train/assessment tasks. No human dataset.
TRAIN = (
    ("+", ((1, 3), (2, 3))), ("*", ((2, 5), (3, 7))),
    ("+", ((1, 2), (2, 5))), ("+", ((2, 7), (3, 7))),
    ("*", ((1, 4), (2, 9))), ("+", ((2, 3), (1, 7))),
)
ASSESS = (
    ("+", ((3, 8), (2, 8))), ("*", ((3, 5), (2, 7))),
    ("+", ((1, 6), (3, 8))),
)


def new_tutor(problem):
    from tutorgym.env_classes.misc.fraction_arith.fractions import FractionArithmetic
    op, fracs = problem
    env = FractionArithmetic(n_fracs=2)
    env.set_problem(op=op, fracs=fracs)
    return env


def legal_demo(env):
    demos = env.get_all_demos()
    if not demos:
        raise RuntimeError("nonterminal tutor state has no legal demonstration")
    demo = min(demos, key=lambda a: tuple(map(str, a.as_tuple())))
    if env.check(demo) <= 0:
        raise RuntimeError("upstream tutor rejected its own demonstration")
    return demo


def run_problem(agent, problem, *, teaching=False, oracle=False):
    from tutorgym.shared import Action
    if not oracle:
        from apprentice.working_memory.representation import Sai
    env = new_tutor(problem)
    rows = []
    # All accepted moves advance the actual upstream environment. A demo
    # advances after a wrong or missing response. No synthetic state rewrite.
    for _ in range(20):
        state = env.get_state()
        if state.get_annotation("is_done", False):
            return rows
        raw = {} if oracle else (agent.request(copy.deepcopy(state.objs)) or {})
        action = legal_demo(env) if oracle else (Action(raw) if raw else None)
        accepted = action is not None and env.check(action) > 0
        outcome = "correct" if accepted else ("wrong" if action is not None else "no_proposal")
        # Score before revealing a legal action to the learner.
        if not oracle and teaching and action is not None:
            agent.train(copy.deepcopy(state.objs),
                        sai=Sai(raw["selection"], raw["action"], raw["inputs"]),
                        rhs_id=raw["rhs_id"], mapping=agent.prev_skill_app.mapping,
                        reward=1 if accepted else -1)
        applied = action if accepted else legal_demo(env)
        if not oracle and teaching and not accepted:
            sel, kind, value = applied.as_tuple()
            agent.train(copy.deepcopy(state.objs),
                        sai=Sai(sel, kind, {"value": value}), reward=1)
        # This label uses the applied transition, not the incorrect proposal.
        rows.append({"outcome": outcome, "field": applied.selection,
                     "proposal": list(action.as_tuple()) if action is not None else None,
                     "applied": list(applied.as_tuple())})
        if env.check(applied) <= 0:
            raise RuntimeError("illegal transition")
        env.apply(applied)
    raise RuntimeError("tutor did not terminate within the bounded step count")


def run_tasks(agent, tasks, *, teaching=False, oracle=False):
    return [run_problem(agent, p, teaching=teaching, oracle=oracle) for p in tasks]


def summary(traces):
    rows = [row for trace in traces for row in trace]
    math = [row for row in rows if row["field"] != "done"]
    return {"problems": len(traces), "steps": len(rows),
            "outcomes": dict(collections.Counter(row["outcome"] for row in rows)),
            "math_steps": len(math),
            "correct_math_steps": sum(row["outcome"] == "correct" for row in math),
            "unassisted_complete_problems": sum(all(r["outcome"] == "correct" for r in t)
                                                for t in traces)}


def oracle_suite():
    traces = run_tasks(None, TRAIN + ASSESS, oracle=True)
    result = summary(traces)
    # Three same-denominator additions, three products and three
    # unlike-denominator additions = 3*3 + 3*3 + 3*8 = 42 steps.
    assert result["problems"] == 9 and result["steps"] == 42, result
    assert result["outcomes"] == {"correct": 42}, result
    assert result["correct_math_steps"] == 33, result
    return {"mode": "oracle", "tutorgym_pin": PIN,
            "synthetic_only": True, "metrics": result, "status": "PASS"}


def native_suite():
    import numpy as np
    from apprentice_learner.checkpoint import checkpoint, loads
    from apprentice_learner.native import ApprenticeIdentityPopulation
    random.seed(2026)
    np.random.seed(2026)
    with tempfile.TemporaryDirectory(prefix="iel-tutorgym-") as tmp:
        root = Path(tmp) / "store"
        pop = ApprenticeIdentityPopulation(root, create=True)
        base = pop.create()
        initial = pop.checkpoint_of(base)
        standalone = loads(copy.deepcopy(initial))
        left, right = pop.fork(base), pop.fork(base)
        expected = run_tasks(standalone, TRAIN[:3], teaching=True)
        agent = pop.load(left)
        observed = run_tasks(agent, TRAIN[:3], teaching=True)
        assert expected == observed
        pop.commit(left, agent, expected_checkpoint=initial)
        assert checkpoint(standalone) == pop.checkpoint_of(left)
        prefix = pop.checkpoint_of(left)
        assert pop.checkpoint_of(base) == initial == pop.checkpoint_of(right)
        # Reopen through the actual SDK, not a mock.
        pop = ApprenticeIdentityPopulation(root)
        restored = pop.load(left)
        suffix_expected = run_tasks(standalone, TRAIN[3:], teaching=True)
        suffix = run_tasks(restored, TRAIN[3:], teaching=True)
        assert suffix_expected == suffix
        pop.commit(left, restored, expected_checkpoint=prefix)
        assert checkpoint(standalone) == pop.checkpoint_of(left)
        assert pop.checkpoint_of(base) == initial == pop.checkpoint_of(right)
        learned = pop.checkpoint_of(left)
        assessment_expected = run_tasks(standalone, ASSESS)
        assessment = run_tasks(pop.load(left), ASSESS)
        assert assessment == assessment_expected
        # Assessment may alter transient request/RNG state, but is not
        # trained or committed; the stored training checkpoint is intact.
        assert pop.checkpoint_of(left) == learned
        return {"mode": "native", "tutorgym_pin": PIN, "synthetic_only": True,
                "training": summary(observed + suffix),
                "assessment": summary(assessment), "identities": 3,
                "exact_trace_and_checkpoint_equality": True,
                "independent_parent_and_sibling": True,
                "fresh_interpreter_tested_here": False, "status": "PASS"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("oracle", "native"))
    args = parser.parse_args()
    # Upstream prints internal tutor traces. Emit aggregate evidence only.
    with contextlib.redirect_stdout(io.StringIO()):
        result = oracle_suite() if args.mode == "oracle" else native_suite()
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
