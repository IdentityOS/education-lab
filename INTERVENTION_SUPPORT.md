# Intervention support matrix (outcome-free)

This matrix is derived from the unchanged reference engine's structure, not from
dataset outcomes. It states what the simulation can vary and what it cannot. It
does not say that a representable contrast is a causally valid prediction.

## What the engine actually does

`learner_engine.py` is an empirical resampler. It builds donor pools of joint
events `(correct, milliseconds, hint_count, attempt_count)` keyed by
`(skill, difficulty, last_outcome, success_rate_bin, exposure_bin, previous_hint)`
and draws one event on each `step`. Difficulty comes from a fixed item/skill
lookup. There is no teacher, no content semantics, no time decay, no affect, and
no reward model.

A contrast is **representable** when the experiment differs only in a knob the
engine already has: which items are practiced, in what order, for how long, when
practice stops, which items assess, and whether the reduced `baseline` context is
used.

## Representable intervention classes (simulation contrasts)

| Class | Knob in code | Endpoint(s) |
|---|---|---|
| `stopping_rule_consecutive_correct` | `run_arm(... threshold ...)` | practice_questions, threshold_attainment, first_response_seconds, assessment_accuracy |
| `practice_length_cap` | practice list length before the threshold break | practice_questions, threshold_attainment |
| `practice_item_order` | per-learner schedule; `Classroom.run` fixed/reactive/persistent | all four endpoints |
| `practice_assessment_allocation` | `curricula()` `items[1::4]` split | all four endpoints |
| `assessment_length` | number of assessment draws in `run_arm` | assessment_accuracy |
| `baseline_context_ablation` | `Engine.step(..., baseline=True)` | all four endpoints |

These are candidate representable classes, not sufficient grounds to emit a
trial prediction. Only the stopping-rule runner is currently implemented.
Every candidate also requires independently certified population, arm parameters,
item mapping, endpoint definition, and assignment-unit matching before use.

## Supported endpoints and units

| Endpoint | Unit | Meaning |
|---|---|---|
| `practice_questions` | `questions` | count of practice steps before stopping |
| `threshold_attainment` | `proportion` | fraction reaching the consecutive-correct rule |
| `first_response_seconds` | `seconds` | sum of nonnegative sampled first-response times; **not** session or active-learning duration |
| `assessment_accuracy` | `proportion` | immediate simulated assessment correctness |

Anything else is out of scope for this model.

## Unsupported interventions (declared before outcomes)

| Intervention | Why unsupported |
|---|---|
| Hint timing, hint content, feedback messages | Hints are sampled from historical joint events; the engine cannot impose or alter them. |
| Elapsed time, spacing, forgetting, retention | The engine samples milliseconds but has no temporal state or decay. |
| Affect, motivation, engagement, boredom, confusion | Not modeled; behavioral labels are not mental states. |
| Rewards, XP, badges, gamification | No reward or utility model. |
| Content redesign, worked examples, scaffolded tasks | Items are fixed empirical lookups; no content semantics. |
| Teacher practice, professional development, dashboards | No teacher or classroom model. |
| Social comparison, peer effects, norms | No peers. |
| Messaging, nudges, reminders | No message channel or response model. |
| Adaptive difficulty as a causal treatment | Difficulty is a fixed lookup, not updated by policy. |
| Proctoring, unauthorized-help detection | Not modeled. |
| Long-term transfer or delayed post-test | No retention model. |
| Clustered or repeated-assignment inference | The simulation is independent learners; the current scorer uses a naive individual-randomization approximation. |

## Consequences for prediction

- A trial maps to a prediction only if its intervention is in the supported
  class list **and** its endpoint/unit is in the supported endpoint table.
- Otherwise the prediction must be `{"status": "unsupported", "reason": ...}`
  and excluded from effect-error summaries.
- Do not pool endpoints or units, and do not treat the simulation interval as a
  predictive interval for children.
- Interoperability and internal consistency are not measurement validity.
