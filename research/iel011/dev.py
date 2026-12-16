"""Development pass: implementation checks only.

Runs Bank D (already examined in IEL-010) and the two structural worlds used to
check that the engine and the guard behave as specified. Development output is
never reported as confirmation and is not used to tune any threshold.
"""
from __future__ import annotations

import json
import time

import core as c
import runner
import scenarios

METHODS = c.METHODS
REPS = 100


def main():
    start = time.monotonic()
    guard = scenarios.guard_parameters()
    rows = []

    # Bank D: must reproduce IEL-010's exact EIG / sign-MI paths.
    for i, world in enumerate(c.BANK_D):
        res = runner.run_scenario(
            world, "D", ("eig", "sign_mi", "guarded"), REPS, 10000 + i, **guard
        )
        rows.append(dict(group="bank_D", world=world.name or f"D{i}", effect=c.world_effect(world), **res))

    # Two structural worlds, all methods: engine and guard sanity only.
    for world in scenarios.misspecified_worlds()[:2]:
        res = runner.run_scenario(
            world, "M", METHODS, REPS, 90000, **guard
        )
        rows.append(dict(group="dev_structural", world=world.name, effect=c.world_effect(world), **res))

    summary = {}
    for group in ("bank_D", "dev_structural"):
        subset = [r for r in rows if r["group"] == group]
        summary[group] = {
            m: {
                k: float(sum(r[m][k] for r in subset) / len(subset))
                for k in ("correct", "wrong", "abstain", "learners")
            }
            for m in subset[0]
            if m not in ("group", "world", "effect")
        }

    out = dict(
        note="development only; not confirmation evidence",
        reps=REPS,
        guard=guard,
        summary=summary,
        rows=rows,
        elapsed=time.monotonic() - start,
    )
    with open("dev.json", "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True, allow_nan=False)
    print(json.dumps(summary, indent=2))
    print("elapsed", round(out["elapsed"], 2))


if __name__ == "__main__":
    main()
