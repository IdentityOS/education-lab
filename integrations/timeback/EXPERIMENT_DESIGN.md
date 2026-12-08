# IEL Controlled Experiment Design — Attentive Reasoning vs Disengagement vs Active Confusion

Status: **design only. Not executed.** No learner, human or synthetic, has been
run through this protocol. No inferential result exists.

This document specifies a controlled comparison of three *observable behavior
patterns* in a synthetic TimeBack sandbox tenant. It does not claim that the
patterns measure a psychological state, a clinical condition, or an educational
construct. Labels are operational names for event signatures, not diagnoses.

---

## 1. Question

Given identical curriculum content, item set, timing budget, and session
boundaries, do three manipulated interaction patterns produce distinguishable,
stable Caliper event signatures that a downstream consumer could separate?

The three patterns:

| Label | Operational definition (behavior we script) |
| --- | --- |
| **Attentive reasoning** | Reads each item, responds once, latency in a moderate band, accuracy high, no hint use, completes on schedule. |
| **Disengagement** | Stops interacting mid-set; long terminal inactivity; few or no responses; abandons or times out. |
| **Active confusion** | Repeated attempts on the same items, hint requests, high latency variance, accuracy low, revisits earlier items. |

These are *behavioral scripts*, not states of mind. A pattern of clicks is not
evidence of confusion any more than a 202 is evidence of learning.

## 2. Held constant

To keep the comparison fair, every condition shares:

- the same lesson and unit ids (`curriculum/lesson`, `curriculum/unit`);
- the same ordered item set and item text;
- the same total time budget and the same session start/end rules;
- the same client, device profile, and pacing clock;
- the same `edApp`, sensor, and envelope version;
- the same learner tenant and prior XP state (start from a clean synthetic user);
- the same event types emitted, differing only in timing, count, and outcome.

Only the scripted behavior differs. Content, UI, and environment do not.

## 3. Independent and dependent variables

**Independent variable:** the behavior script (three levels).

**Dependent observables (from Caliper events only):**

| Observable | Source event | How derived |
| --- | --- | --- |
| Response count per item | `AssessmentItemEvent` Answered | count by `object.id` |
| Response latency | Answered `eventTime` − Started `eventTime` | delta per item |
| Latency dispersion | same | interquartile range / median |
| Accuracy | `GradeEvent` or graded Answered | correct / attempted |
| Hint or retry count | Answered repeats, hint events | count per item |
| Revisit count | Started events for already-seen items | count |
| Terminal inactivity | last event time before `LoggedOut`/timeout | gap |
| Session duration | `SessionEvent` boundaries | endedAtTime − startedAtTime |
| Completion | `AssignableEvent` Completed | present / absent |

## 4. Event sequence per condition

All conditions use the same skeleton; only timings and outcomes change.

```text
SessionEvent LoggedIn
  AssessmentItemEvent Started   (item i)
  AssessmentItemEvent Answered  (item i)      # may repeat for confusion
  GradeEvent                    (item i)      # may be absent for disengagement
  ...
AssignableEvent Started / Completed
SessionEvent LoggedOut | TimedOut | (abandon)
```

`session` is named explicitly by the `SessionEvent` id, so the script controls
boundaries rather than relying on `auto-create`. Every entity id is unique
across types, per the ingest contract.

## 5. Sample and repetitions

- Synthetic learners only, one per replicate, inside the publisher's own tenant.
- Minimum 3 replicates per condition to expose gross instability; more if the
  variance is large. Repetition count is a design parameter, not a claim.
- Fixed, pre-registered item order and timing seeds so runs are reproducible.
- Order of conditions counterbalanced across replicates to avoid warm-up drift.

## 6. Analysis plan (designed, not run)

1. Reduce each replicate to the observable vector in section 3.
2. Report per-condition medians and ranges, not just means.
3. Check separation with a simple distance measure (e.g. normalized Euclidean or
   a shallow classifier) and report leave-one-replicate-out accuracy.
4. Treat a single misclassified replicate as evidence of overlap, not noise to
   be tuned away.
5. Pre-register the decision rule before running: a condition is "separable"
   only if leave-one-out accuracy is clearly above chance and intervals do not
   overlap on the majority of observables.

No p-values are promised, and no effect size is asserted in advance.

## 7. Confounds and threats

- **Script realism.** Hand-authored synthetic timings may be too clean, inflating
  separability. Mitigate with jitter drawn from a fixed distribution.
- **Auto-create zero duration.** A single event mints a zero-length session.
  Explicit `SessionEvent` boundaries are required for duration to mean anything.
- **Order effects.** Counterbalance conditions.
- **Instrumentation leakage.** If the client emits different event types per
  condition, the classifier may learn the harness, not the behavior. Keep the
  event vocabulary identical.
- **Construct validity.** Separability of event signatures says nothing about
  whether a real student is confused. That would require human subjects work and
  independent validation, which this design does not provide.

## 8. Preconditions and stop rules

The experiment may run only when:

- Signals `insights.readonly` (or an equivalent read path) is granted, so the
  derived metrics can actually be observed; and
- the write budget for the exercise is explicitly authorized.

Stop immediately if any event is rejected (`4xx`/`409`), if two conditions
produce identical observable vectors, or if the read path is unavailable. Do not
substitute fabricated analytics for missing reads.

## 9. Explicit non-claims

- This is not a study of attention, disengagement, or confusion as mental states.
- Interoperability with Caliper is not measurement validity.
- Success here would mean "the scripted signatures are separable in this
  tenant", nothing more.
- No real student data, and no production tenant, is involved.
