"""SD01 analysis only. Run with PYTHONPATH including IEL and pinned IdentityOS."""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from workbench.population import Population
from workbench.learners.practice import expected_score

root = Path(sys.argv[1])
root.mkdir(exist_ok=False)
M, S = "massed", "spaced"


def train(items, mode):
    return dict(type="practice", items=items, mode=mode)


def wait(ticks):
    return dict(type="advance", ticks=ticks)


def block(start):
    rows = defaultdict(list)
    for first in range(start, start+128, 8):
        pop = Population.initialize(root / str(first), "sd01", seeds=list(range(first, first+8)))
        bases = pop.learner_ids()
        with pop.batch():
            for base in bases:
                original = pop.state(base)

                def series(name, events, delays):
                    fork = pop.fork(base, name)["learner_id"]
                    previous = 0
                    result = {}
                    for delay in delays:
                        state = pop.apply_many(fork, events+[wait(delay-previous)])["state"]
                        previous, events = delay, []
                        for skill in ("target", "transfer"):
                            result[delay, skill] = 100*expected_score(state, skill, pop.config)
                    return result

                def compare(name, a, b):
                    for (t, skill), value in a.items():
                        rows[f"{name}/{t}/{skill}"].append(value-b[t, skill])

                single, late, distributed = {}, {}, {}
                for mode in (M, S):
                    single[mode] = series("early"+mode, [train(8, mode)], [4, 12])
                    late[mode] = series("late"+mode, [wait(3), train(8, mode)], [1, 9])
                    distributed[mode] = series("split"+mode, [train(2, mode), wait(1)]*3+
                                               [train(2, mode)], [1, 9])
                    same = series("check"+mode, [train(2, mode)]*4, [4, 12])
                    assert all(abs(same[k]-single[mode][k]) < 1e-10 for k in same)
                for label, sm, mm in (("default", S, M), ("sharedM", M, M), ("sharedS", S, S)):
                    split = {(t+3, k): v for (t, k), v in distributed[sm].items()}
                    aligned = {(t+3, k): v for (t, k), v in late[mm].items()}
                    compare(label+"-original", split, single[mm])
                    compare(label+"-aligned", split, aligned)
                for scale in (1, 2, 4, 8):
                    def week(name, events):
                        result = series(name+str(scale), events, [scale, 4*scale])
                        return {(t//scale, k): v for (t, k), v in result.items() if k == "target"}
                    compare(f"spacing{scale}", week("five", [train(5,S),wait(scale),train(5,S)]),
                            week("ten", [train(10,M)]))
                    compare(f"dose{scale}", week("nine", [train(9,M)]), week("three", [train(3,M)]))
                assert original == pop.state(base)
        print(first, file=sys.stderr, flush=True)
    assert len(rows) == 40 and all(len(v)==128 for v in rows.values())
    return {k: dict(mean=statistics.fmean(v), low=min(v), high=max(v), n=len(v))
            for k,v in rows.items()}


print(json.dumps({start:block(start) for start in [81000,91000]}, indent=2, sort_keys=True))
