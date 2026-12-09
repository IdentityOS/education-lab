"""IEL-001: paired retained versus reset learner checkpoint on invented tasks."""
from __future__ import annotations

import collections
import contextlib
import copy
import io
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from integrations.tutorgym.closed_loop import PIN, TRAIN, ASSESS, new_tutor, run_tasks, summary

SEEDS = (2026, 2027, 2028)

def strict_problem(agent, problem):
    """Stop on first wrong/missing proposal; no demos, reward or training."""
    from tutorgym.shared import Action
    env = new_tutor(problem)
    accepted = 0
    accepted_math = 0
    for _ in range(20):
        state = env.get_state()
        if state.get_annotation("is_done", False):
            return {"solved": True, "accepted_steps": accepted,
                    "accepted_math_steps": accepted_math, "stop": "done"}
        raw = agent.request(copy.deepcopy(state.objs)) or {}
        if not raw:
            return {"solved": False, "accepted_steps": accepted,
                    "accepted_math_steps": accepted_math, "stop": "no_proposal"}
        action = Action(raw)
        if env.check(action) <= 0:
            return {"solved": False, "accepted_steps": accepted,
                    "accepted_math_steps": accepted_math, "stop": "wrong"}
        env.apply(action)
        accepted += 1
        accepted_math += int(action.selection != "done")
    if env.get_state().get_annotation("is_done", False):
        return {"solved": True, "accepted_steps": accepted,
                "accepted_math_steps": accepted_math, "stop": "done"}
    raise RuntimeError("unassisted assessment exceeded step bound")

def assess(pop, identity):
    before = pop.checkpoint_of(identity)
    # Reload independently for each problem, preventing assessment carry-over.
    strict = [strict_problem(pop.load(identity), problem) for problem in ASSESS]
    assisted = summary([run_tasks(pop.load(identity), (p,))[0] for p in ASSESS])
    assert pop.checkpoint_of(identity) == before
    return {"strict": strict, "solved": sum(x["solved"] for x in strict),
            "accepted_math_prefix": sum(x["accepted_math_steps"] for x in strict),
            "assisted_state_diagnostic": assisted}

def paired(seed):
    import numpy as np
    from apprentice_learner.native import ApprenticeIdentityPopulation, digest
    random.seed(seed)
    np.random.seed(seed)
    with tempfile.TemporaryDirectory(prefix="iel-001-") as tmp:
        root = Path(tmp) / "store"
        pop = ApprenticeIdentityPopulation(root, create=True)
        base = pop.create()
        initial = pop.checkpoint_of(base)
        retained, reset = pop.fork(base), pop.fork(base)
        traces = []
        for identity in (retained, reset):
            agent = pop.load(identity)
            traces.append(run_tasks(agent, TRAIN, teaching=True))
            pop.commit(identity, agent, expected_checkpoint=initial)
        assert traces[0] == traces[1], "different training exposures"
        learned = pop.checkpoint_of(retained)
        assert learned == pop.checkpoint_of(reset), "unequal pre-reset state"
        assert digest(initial) != digest(learned), "no checkpoint change"
        # Both arms experienced identical training. Manipulate only the saved
        # checkpoint before reopening the native store. This is a full-state
        # ablation (including RNG), not the historical AL one-back mechanism.
        pop.commit(reset, pop.load(base), expected_checkpoint=learned)
        pop = ApprenticeIdentityPopulation(root)
        assert pop.checkpoint_of(retained) == learned
        assert pop.checkpoint_of(reset) == initial == pop.checkpoint_of(base)
        a, b, z = assess(pop, retained), assess(pop, reset), assess(pop, base)
        assert b == z, "reset differs from never-trained negative control"
        return {"seed": seed, "training": summary(traces[0]),
                "matched_training": True, "reset_equals_initial": True,
                "retained": a, "reset": b, "never_trained": z,
                "delta_solved": a["solved"] - b["solved"],
                "delta_math_prefix": a["accepted_math_prefix"] - b["accepted_math_prefix"]}

def main():
    with contextlib.redirect_stdout(io.StringIO()):
        pairs = [paired(seed) for seed in SEEDS]
    totals = {arm: {"solved": sum(p[arm]["solved"] for p in pairs),
                     "accepted_math_prefix": sum(p[arm]["accepted_math_prefix"] for p in pairs),
                     "assisted_correct_math": sum(p[arm]["assisted_state_diagnostic"]["correct_math_steps"] for p in pairs)}
              for arm in ("retained", "reset", "never_trained")}
    result = {"experiment": "IEL-001", "tutorgym_pin": PIN, "synthetic_only": True,
              "seeds": list(SEEDS), "problems_per_arm": len(SEEDS)*len(ASSESS),
              "primary_endpoint": "strict problems solved without demos or feedback",
              "pairs": pairs, "totals": totals, "status": "PASS"}
    print(json.dumps(result, sort_keys=True))

if __name__ == "__main__":
    main()
