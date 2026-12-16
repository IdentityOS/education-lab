# Independent validation protocol (prespecified template)

Status: **not executed, not independently reviewed.** This is a protocol that a
custodian and validator can adopt. Writing it does not satisfy the
human-validation milestone; only an executed, independently scored validation
does.

Version 1.0, 2026-12-15. Parent: `docs/research/IEL-011-FINDINGS.md`.

---

## 1. Claim under test

The claim is deliberately narrow:

> Given an outcome-free description of a randomized two-arm instructional
> experiment, a decision procedure can predict the **sign** of the delayed
> posttest difference, or abstain, better than simple baselines, before the
> outcome is known to it.

This is *not* a claim that the procedure models children, that it transports
across contexts, or that it should guide a real school's decisions.

---

## 2. Why this protocol exists

IEL-010 and IEL-011 are synthetic. They can establish internal consistency and
expose failure modes; they cannot establish anticipation of real outcomes. The
prior cycle repeatedly mistook reproduced simulation for independent evidence.
This protocol forces the missing step: a prediction frozen before an outcome the
predictor does not control, scored by a third party.

---

## 3. Roles and custody

1. **Custodian** — holds `outcomes.json` and any restricted records. Hashes the
   outcomes before predictions are collected. Does not reveal outcomes until
   step 6.
2. **Validator** — receives only `task.json`, the schemas, `score.py` and this
   protocol. Submits `predictions.json` with a hash, plus a written exposure
   attestation (see §6.1).
3. **Scorer** — runs `validation_package/score.py` on the three files and
   publishes the report. May be the custodian or an uninvolved third party.
4. **Auditor** (optional) — checks that the hashes, dates and role separation are
   consistent with this protocol.

No person may hold both the validator and custodian roles for the same task set.

---

## 4. Task set

### 4.1 Eligibility

A task is eligible only if all of the following hold:

- It is a randomized contrast between two instructional conditions.
- The primary outcome is measured after the intervention, not during it.
- The outcome is a score with a defined direction (higher is better, or the
  direction is stated).
- The unit of randomization and the unit of analysis are recorded.
- The contrast can be stated as "A minus B" without ambiguity.
- The custodian can supply an effect in percentage points and its uncertainty,
  or the raw arm summaries needed to compute them.

### 4.2 Exclusions, fixed before outcomes are seen

- Multiple-treatment arms collapsed without a stated rule.
- Outcomes with known differential attrition above a prespecified ceiling.
- Experiments whose primary outcome was changed after the fact.
- Any experiment the validator has already analysed or published on.

Exclusions are recorded with reasons; deleting a task after seeing its outcome
is a protocol deviation.

### 4.3 Size

The minimum is **20 material tasks**. With 20 tasks, an observed accuracy of
75% has a 95% Wilson interval of roughly 53–89%; the interval is wide, and the
protocol must say so rather than over-claim. More tasks are better; 40 halves
the interval width. If fewer than 20 are available, report the result as
descriptive, not inferential.

Null tasks (|effect| below threshold) are reported separately and are never
pooled into sign accuracy.

---

## 5. Materiality threshold

The threshold is fixed by the custodian **before** predictions and is recorded in
`outcomes.json` as `materiality_threshold_pp`. It must be a finite, strictly
positive number; a zero threshold is refused by `score.py` because it makes
every non-zero effect material. A default of **2 percentage points** is
defensible for posttest accuracy; any other value must be justified by the
custodian in terms of practical significance, not by the observed distribution
of effects.

The threshold is not tuned after seeing predictions. If a different threshold is
wanted, it must be prespecified as a secondary analysis with a stated rationale.

---

## 6. Freeze and blinding

1. Custodian commits `task.json` (hash `H_task`).
2. Custodian commits `outcomes.json` (hash `H_out`) and records the commit time.
3. Validator receives `task.json` and records the time it was received.
4. Validator submits `predictions.json` (hash `H_pred`, timestamp).
5. Custodian releases `outcomes.json`.
6. Scorer runs `score.py` with the three files and publishes the report.

`H_task` and `H_pred` must both predate the release of `outcomes.json`. The
custodian must state, in writing, who had access to outcomes before step 5.

A Git commit timestamp is provenance; it is not a trusted timestamp authority.
If a stronger guarantee is needed, use a third-party timestamping service and
say so.

### 6.1 Exposure attestation and evidence classification

Every validator, whether human or model, must submit a written attestation
before receiving `task.json` stating:

- the model name/version, owner and training cutoff, or the human validator's
  relevant publications and prior analyses;
- whether the source archive, the named experiments, or the outcomes appeared
  in training data, were analysed previously, or are otherwise known to the
  validator;
- a commitment not to search for, look up or retrieve outcomes during
  prediction;
- the date and signature.

If a model or human has seen the archive or the task outcomes, the exercise is
**retrospective human benchmarking (A)**, not blinded historical evaluation (B),
regardless of the custodian. Each report must label itself **A**, **B** or
**C**:

- **A** — retrospective benchmarking; outcomes were known or could have been
  seen by the validator.
- **B** — blinded historical-intervention evaluation; outcomes were held by a
  custodian and released only after predictions were frozen, and the validator
  attests it was unexposed.
- **C** — prospective independent validation; the outcome did not exist when
  predictions were made.

See `docs/validation/OUTCOME-LEAKAGE-AUDIT.md` for the full leakage analysis.
Task manifests must use opaque IDs and omit author names, experiment titles,
URLs and unique outcome labels; re-identifiable tasks are excluded.

---

## 7. Baselines (the comparison must be honest)

Every result is reported against at least:

- **Uniform baseline:** always predict `no_material_difference`, or always
  predict the majority class. Its accuracy on the task set is reported.
- **Simple heuristic:** predict positive if the more-intensive arm is A, else
  negative. This is the "more practice is better" baseline.
- **Published comparator:** Model Human Learners (MacLellan, 2025,
  arXiv:2502.02456), if the authors permit and the task format matches. If it is
  not run, say so; do not imply a comparison that was not made.

The procedure is only interesting if it beats the simple heuristic. Beating the
uniform baseline is a low bar and must not be reported as success on its own.

---

## 8. Metrics and decision rule

Primary: `accuracy_all` (abstentions as failures), with a 95% Wilson interval.

Secondary, all prespecified:
- `sign_accuracy_material`
- rate of confident wrong-sign predictions
- `abstention_rate`
- `null_accuracy`
- `mean_brier` against the uniform baseline of 0.667
- `accuracy_decided`

**Success** requires all of:
1. `accuracy_all` point estimate ≥ 0.75.
2. Lower bound of the 95% Wilson interval > the simple heuristic's point
   estimate.
3. Confident wrong-sign rate ≤ 0.10 on material tasks.

**Inconclusive** if the interval overlaps the heuristic but the point estimate is
higher.
**Negative** if the point estimate is at or below the heuristic, or the
confident wrong-sign rate exceeds 0.10.

Any outcome, including negative, is published. A negative result is a valid
completion of the protocol.

---

## 9. Multiplicity

- One primary metric, one primary comparison (simple heuristic).
- All secondary metrics are labelled secondary and reported with intervals.
- No subgroup analysis is confirmatory unless prespecified with its own
  threshold.
- If more than one validator is used, their predictions are reported separately
  and pooled only under a stated rule.

---

## 10. What this would establish

If executed and successful: that a decision procedure, applied blind to
outcome-free descriptions, anticipates the sign of real randomized instructional
contrasts better than a stated heuristic, on a specified task set, with a stated
uncertainty. That is a genuine, if narrow, piece of human evidence.

## 11. What it would not establish

- That the procedure models learning or transfer.
- That it works in a different population, language, device context or
  curriculum.
- That it should guide a real decision without local review.
- That it is safe for children or appropriate for a specific school.
- Causal identification beyond the original experiments' own design.

It would move the human-validation milestone only if the custodian and scorer are
genuinely independent of IEL and the predictions were frozen before outcomes.

---

## 12. Ethics and data stewardship

- Follow the custodian's terms exactly. The ASSISTments terms forbid
  redistribution; the custodian keeps the data.
- Publish only aggregate outcomes, never individual records.
- No de-anonymisation, linkage or re-identification.
- Any study with children requires the relevant ethics approval, school
  permission, and parent/guardian consent and child assent. This protocol is a
  secondary-analysis design and does not itself authorise contact with children.
- A validator's participation is not endorsement, authorship or partnership
  unless separately agreed in writing.

---

## 13. Stop conditions

Stop and report a blocker if:

- No custodian can be found who will hold outcomes and honour the freeze.
- The task set cannot reach 20 eligible material contrasts.
- The only available data is already public and the validator has seen it.
- Terms forbid the required use.
- Any role separation is impossible.
- No validator can provide a credible exposure attestation (§6.1).

A documented blocker is an acceptable outcome and must not be converted into a
pass.
