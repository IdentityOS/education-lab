# TutorGym closed-loop benchmark (research prototype)

Credit: Daniel Weitekamp, Momin Siddiqui and Christopher MacLellan,
[TutorGym: A Testbed for Evaluating AI Agents as Tutors and Students](https://arxiv.org/abs/2505.01563)
(AIED 2025), [source](https://github.com/Teachable-AI-Lab/tutor_gym) (MIT).
Upstream TutorGym is used as a dependency, not reimplemented or vendored.
See [Apprentice Learner report](../../APPRENTICE_LEARNER_REPORT.md) and
[project acknowledgments](../../ACKNOWLEDGMENTS.md).

Pin: TutorGym `772f5cdca5dd9b583696af10043de7ee8cdcd23e`. Selected environment: upstream
`FractionArithmetic`, not the recorded-state replay driver.
Only invented problem configurations are used. No human data, no paid
inference, no external tutor services. This is a new engineering
benchmark, not reproduction of the TutorGym paper or a human learning curve.

## Why

The previous replay fed the learner canonical recorded states after each
proposal. Here the real tutor checks and applies accepted actions; other
proposals receive corrective feedback during training and a legal
demonstration advances the state. Keep spontaneous correct math steps,
Done presses, wrong proposals and missing proposals separate. During
assessment the agent receives no training, even if a legal demo advances
the environment. That assisted-state assessment is not unaided problem solving.

## Run

`oracle` is an upper-bound harness sanity check with access to the tutor's
demonstrations. It is not a model of a student. `native` compares real
Apprentice Learner standalone and IdentityOS-backed trajectories after a
problem-boundary reload and across two independent branches. This reuses
the pinned, limited AL configuration from PR #16; no claim about DIPL.

Use the synthetic-only checkout helper to put the relevant upstream source
on PYTHONPATH, and a fresh compatible virtual environment.

```sh
bash integrations/tutorgym/checkout-source.sh /tmp/tutorgym-source
python -m pip install -r integrations/tutorgym/requirements.txt
PYTHONPATH=/tmp/tutorgym-source:${PYTHONPATH:-} PYTHONHASHSEED=0 \
  python integrations/tutorgym/closed_loop.py oracle
# In the existing isolated PR #16 environment with the genuine AL and SDK:
PYTHONPATH=/tmp/tutorgym-source:${PYTHONPATH:-} PYTHONHASHSEED=0 \
  python integrations/tutorgym/closed_loop.py native
```

The native mode asserts equality of complete scored action traces and
checkpoints, parent/sibling isolation, and independent continuation
under the same inputs; it does not restart the interpreter itself.
The prior AL PR contains the distinct fresh-interpreter test. No
performance threshold is used to hide negative findings. Store contents
and per-step traces remain local; output is aggregate only.

## Next scientific gate

Design a preregistered intervention contrast extension to TutorGym:
matched learners, curriculum/schedule, explicitly manipulated feedback or
practice policy, a shared unassisted assessment rubric, blinded external
observed outcomes, and a no-effect baseline. Report unsupported contrasts,
uncertainty and null results. A native state checkpoint is not evidence
of causal validity. No E-TRIALS outcome files are opened for this work.
