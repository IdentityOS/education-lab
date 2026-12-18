# IEL Research Workbench v1

> **v2 platform preview (2026-12-16):** the workbench now also provides an
> extensible plugin interface, persistent native synthetic learner populations,
> durable subprocess jobs with cancellation/recovery, integrity verification,
> package export, scientific reproduction comparison, and a local browser study
> wizard. See [PLATFORM.md](PLATFORM.md), [TUTORIAL.md](TUTORIAL.md),
> [EXTENSIONS.md](EXTENSIONS.md) and [REPRODUCIBILITY.md](REPRODUCIBILITY.md).
> This is still preparatory tooling: no human validation, external independent
> reproduction or readiness promotion.

# IEL Research Workbench v1

An executable workbench for the IdentityOS Education Lab experiments. It exists
to replace prose claims with commands that either run, block for a precise
reason, or fail visibly.

## What it does

- Loads a unified registry of IEL-001 … IEL-011 plus the E-TRIALS human benchmark.
- Validates and freezes a machine-readable experiment configuration before execution.
- Executes the real research code for IEL-009, IEL-010, IEL-011 and the E-TRIALS benchmark.
- Records a manifest with config digest, git commit, environment, command log,
  output hashes, evidence class and limitations.
- Blocks restricted-data experiments instead of substituting synthetic data.
- Exposes a common learner interface with the IEL finite-bank learner and a real
  external `pyBKT` adapter.
- Exports a reproduction package and serves a small local interface that calls
  the CLI rather than inventing results.

## Quick start

```sh
python -m workbench registry
python -m workbench doctor
python -m workbench reproduce --experiment IEL-009 --out /tmp/iel009
python -m workbench reproduce --experiment IEL-010 --out /tmp/iel010
python -m workbench reproduce --experiment IEL-011 --out /tmp/iel011
python -m workbench human --data-dir /path/to/etrials --out /tmp/etrials
python -m workbench learners
python -m workbench learner-demo --learner pybkt
python -m workbench serve --port 8765
python -m workbench acceptance
```

IEL-009/010/011 need `numpy` and `scipy`. The `pyBKT` adapter additionally needs
`pandas` and `pyBKT`; it is optional and reported as missing rather than silently
skipped.

## Companion scripts

- `scripts/reproduce_historical.sh IEL-001` — checks the pinned TutorGym /
  Apprentice Learner setup and exits `3` with the exact blocker if absent.
- `scripts/reproduce_historical.sh IEL-002` — always blocks: the required
  ASSISTments records are restricted and are not in this repository.

## Evidence discipline

| Label | Meaning |
|---|---|
| R1 | Code, artifacts and a command in this repository; reruns agree with the recorded artifacts. Not external independent reproduction. |
| R1-candidate | Code and a command exist, but the pinned external environment was not executed in workbench v1. |
| R2 | Requires restricted data; not reproducible from this repository. |

The registry's `verified_reproducible` flag means "a run in this repository
completed and agreed with the recorded artifacts". It never means independent
human validation.

All workbench reports carry the evidence class of the underlying experiment. The
E-TRIALS benchmark is class A (retrospective human-data benchmarking), not
prospective validation and not a classroom claim.

## Documents

- [Human benchmark](HUMAN-BENCHMARK.md) — protocol, results, contamination and limits.
- [External learner](EXTERNAL-LEARNER.md) — the pyBKT integration and what it does not show.
- [Acceptance test](ACCEPTANCE.md) — clean-room run at `2cd9b17`.
- [Alpha demo](ALPHA-DEMO.md) — the 2027-03-04 listening-meeting script.
- [Handoff](HANDOFF.md) — merge order, decisions, blockers and target reconciliation.

## Tests

```sh
python -m unittest discover -s tests -v
```

The tests cover registry validation, config freeze/tamper detection, provenance
manifests, blocked restricted experiments, human-data aggregation/deduplication,
the prespecified split, metric edge cases, and both learner adapters (the external
adapter is skipped only when its optional dependencies are absent).

## Limitations

- IEL-001 and IEL-003 require pinned external repositories and a native Python
  3.11 environment; workbench v1 records the blocker rather than running them.
- IEL-002 and IEL-004–008 require restricted ASSISTments records; they are not
  reproducible here.
- The E-TRIALS benchmark was frozen after the analyst had inspected aggregate
  feasibility effects; it is retrospective and must be read as class A.
- No external researcher has reproduced the workbench. Self-rerun is execution
  evidence, not independent reproduction.
