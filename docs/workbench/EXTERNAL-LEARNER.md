# External learner integration: pyBKT

## Purpose

The workbench needs at least one learner that is not written by us, to test
whether the common interface can execute a real external implementation. The
first integration is `pyBKT`, an MIT-licensed Bayesian Knowledge Tracing package.

This is an integration test, not evidence that BKT models children well and not
an instructional-effect estimator. The adapter's declared scope says so.

## Interface

`workbench/learners/base.py` defines a small protocol:

- `initialize(seed, **kwargs)`
- `observe(event)`
- `predict(context) -> Prediction(probability, uncertainty, label)`
- `state() -> dict`
- `metadata() -> dict`

`ExperimentSession` wraps a learner with assignment and observation history, so a
future design/adapter harness can be tested against the same interface. The IEL
finite-bank learner (`iel-bank`) and `pybkt` both implement it.

## Adapter behaviour

`workbench/learners/bkt.py`:

- generates a synthetic sequential skill-response dataset when no rows are
  supplied (120 learners × 20 events, seed 2026);
- trains on all but each learner's final response;
- predicts the final response **inside its own sequence**, because BKT's
  prediction at a row depends on earlier rows for that skill;
- reports accuracy, Brier score, mean predicted probability and observed rate.

The synthetic generator is only a fixture. It is not a claim about real students.

## Executed result (2026-12-15)

Command:

```sh
python -m workbench learner-demo --learner pybkt
```

Environment: Python 3.12, `pyBKT` 1.5.0, MIT license, pandas installed in an
isolated virtual environment.

| Quantity | Value |
|---|---:|
| Held-out responses | 120 |
| Accuracy | 0.858 |
| Brier score | 0.122 |
| Mean predicted probability | 0.844 |
| Observed rate | 0.858 |

Fitted parameters: prior 0.0005, learns 0.2497, guesses 0.3673, slips 0.1552,
forgets 0.0. The near-zero prior with a high learn rate reflects the fixture's
rapidly rising mastery, not a finding about children.

The fitted parameters varied in the last few decimal places across local runs
(threading/numerical effects in the external optimizer). The workbench therefore
reports the external evaluation as an executed integration with recorded output,
not as a bitwise-reproducible scientific result.

## What is verified

- The external package installs from PyPI and imports.
- The adapter trains a real model and returns predictions through the common
  interface.
- The workbench test suite runs this adapter when its optional dependencies are
  present and skips it with an explicit reason otherwise.
- `python -m workbench learners` reports availability and license.

## What is not verified

- That BKT is the right learner for the IEL tasks. It predicts item correctness,
  not instructional contrasts.
- That the adapter's synthetic fixture resembles any real cohort.
- That a fitted BKT posterior can be plugged into IEL-010/011 design selection
  without redefining the experiment. That would be a new protocol.
- Apprentice Learner / Model Human Learners integration. `apprentice-aly` was not
  available on PyPI, and no verified public implementation of Model Human
  Learners was found during this mission. It remains the most important untested
  comparator; fabricating an implementation would invalidate the comparison.
