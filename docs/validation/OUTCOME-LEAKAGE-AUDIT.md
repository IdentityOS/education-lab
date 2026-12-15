# Outcome-leakage audit

Date: 2026-12-15.
Scope: the independent-validation package, the E-TRIALS/ASSISTments archive, the
Campus AI `learning-rate` dataset, and the human-evidence claims in the
collaboration documents.
Status: **audit only. No restricted data was accessed, no outcomes were scored,
no one was contacted.**

This audit asks a narrow question: if IEL claims human evidence, what kind of
evidence would it actually have, and what leakage would remain? It distinguishes
three designs that are often conflated.

---

## 1. The three evidence types

### (A) Retrospective human benchmarking

The analyst uses already-collected human data, after the outcomes are known, to
evaluate a model or decision rule. Training and test sets may be separated, but
the analyst has seen the outcome distribution, the task set was chosen with
knowledge of the data, and the model may have been trained on the same records.
This can show that a method fits or predicts a historical dataset. It cannot
show prospective anticipation, and it is vulnerable to leakage at every stage.

### (B) Blinded historical-intervention evaluation

A historical randomized experiment's outcomes are held by a custodian. The
predictor receives only outcome-free task descriptions, submits predictions, and
the outcomes are released only after the predictions are frozen. This is
stronger than (A): the predictor does not see the outcomes during prediction,
and the scoring is reproducible. It is still retrospective: the experiment
already happened, the task set may have been selected with knowledge of the
literature, and the predictor may have been trained on the same archive or on
related experiments. It can support a narrow claim about sign anticipation on a
specified historical task set. It cannot support prospective validation.

### (C) Prospective independent validation

A new experiment is designed and run after the prediction method is frozen. The
outcomes do not exist when the predictions are made. An independent team runs
the experiment, holds the outcomes and scores the predictions. This is the only
design that supports a prospective claim. It requires ethics approval, consent,
a real intervention, and a custodian. IEL has none of these.

**Current status: IEL has no (B) or (C) execution. It has (A)-level public
metadata and a package that could support (B) if a custodian and an exposure
attestation exist.**

---

## 2. E-TRIALS / ASSISTments archive

### 2.1 What it is

- Public OSF node `https://osf.io/59shv/`,
  doi:10.17605/OSF.IO/59SHV, created 2021-09-29.
- `processed_experiment_data.csv` (~20 MB), a larger archive (~83 MB),
  `experiment_descriptions.csv`, `experiment_conditions.csv`, a paper PDF and a
  dataset description.
- The descriptions name an independent variable and a posttest dependent
  variable; the conditions file assigns named arms (for example `control`,
  `treatment1`, …). These are genuine randomized contrasts.
- Terms of use (effective 2020-10-30): cite; no commercial use; publish all
  outcomes openly; no re-identification; **no redistribution**. A collaborator
  must obtain the data from the source.

### 2.2 Leakage risks

| Risk | Why it matters | Control |
|---|---|---|
| **Public outcomes** | The outcomes have been public since 2021. Any model trained on the archive, or on the open web, may have memorized them. | A custodian can withhold outcomes during prediction, but cannot un-train a model. Require a written training-data and exposure attestation; if the model saw the archive, the design is (A), not (B). |
| **Task re-identification** | The task description may name the experiment, authors, year or outcome variable. A determined validator can look up the result. | Use opaque task IDs; remove names, URLs, author names and unique outcome labels; require a no-lookup attestation; have the custodian check. |
| **Selection after outcomes** | Choosing "interesting" or "clean" experiments after seeing results inflates accuracy. | Prespecify eligibility, exclusions and the full task list before predictions; record every excluded experiment and why. |
| **Training/test overlap** | The model may have been trained on the same experiments or on near-duplicates. | Use a temporal holdout after the model's training cutoff, or a non-public subset the model never saw; document the cutoff. |
| **Multi-arm collapse** | Collapsing treatment arms without a rule changes the contrast. | Prespecify a two-arm contrast; exclude multi-arm experiments or state the collapse rule before seeing outcomes. |
| **Clustering** | Students within classes or schools are not independent; naive intervals are too narrow. | Record the unit of randomization and analysis; use cluster-aware uncertainty or report the limitation. |
| **Differential attrition** | Posttest missingness can differ by arm and bias the effect. | Prespecify an attrition ceiling; exclude experiments above it; report attrition. |
| **Outcome switching** | Choosing the posttest after seeing the data is a researcher degree of freedom. | Use the archive's named primary outcome; prespecify any secondary outcome. |
| **Validator identity** | A model validator may have seen the public archive; a human validator may have read the papers. | Require a conflict-of-interest and exposure declaration from every validator. |

### 2.3 What a custodian can and cannot fix

A custodian can fix **new** leakage: it can hold outcomes, release only
outcome-free tasks, freeze predictions and publish hashes. It cannot fix
**memorization** or **prior exposure**. If the predictor is a model trained on
the public archive, a custodian-held exercise is still retrospective. The
custodian model is necessary but not sufficient for (B).

The protocol's hash-and-timestamp workflow is provenance, not a trusted
timestamp authority. A custodian could leak or collude; a validator could look
up an experiment. The protocol must state who had access, when, and what
attestations they signed.

---

## 3. Campus AI `learning-rate` dataset

### 3.1 What it is

- Public repository `Campus-edu-AI/learning-rate`.
- `cleaned_df.parquet` (~49 MB), reported as 1,796,929 interactions from 12,676
  users and 567,012 knowledge components, March–July 2025.
- Accompanying paper: Beauchesne et al., AIED 2026,
  doi:10.1007/978-3-032-29744-0_5.
- No licence file was found in the repository at review time.

### 3.2 What it can and cannot establish

It can support a **retrospective observational replication** of the
learning-rate regularity finding, with simple baselines and uncertainty. It
cannot identify an instructional effect: there is no randomized intervention
arm. It cannot test a decision procedure's causal accuracy. It cannot support a
claim that one practice design is better.

### 3.3 Leakage risks

- The data are public; any model trained on them has seen the outcomes.
- The platform is a single commercial context; the result may not transport.
- The knowledge-component count and filtering choices are researcher degrees of
  freedom; the analysis must be prespecified.
- No licence file means reuse terms are unclear; do not redistribute or
  incorporate the data until clarified in writing.

**Verdict: (A) only. Not human validation, not intervention evidence.**

---

## 4. The validation package, adversarially

### 4.1 What is good

- `task.json` is outcome-free by schema: it has `task_id`, `contrast`, arm
  descriptions, outcome timing and constraints, but no outcome values.
- `outcomes.json` is held by the custodian; `predictions.json` is submitted
  before release.
- `score.py` is standalone, standard-library only, and imports no IEL research
  code. An external validator can read every line.
- Truth is derived from `effect` and a prespecified `materiality_threshold_pp`,
  not from a hand-labelled answer key. This prevents label-shopping.
- The workflow records hashes and timestamps, and the protocol requires role
  separation: no person holds both validator and custodian roles.
- The synthetic example is clearly labelled and exercises positive, negative,
  null, abstain and wrong branches.
- 15 tests pass, including invalid-input and zero-threshold refusal.

### 4.2 Weaknesses and residual leakage

| Issue | Severity | Detail | Recommended control |
|---|---|---|---|
| No training-data attestation | Fixed in protocol | The protocol allowed "a model" as validator without a declaration of what it was trained on. A model trained on E-TRIALS can memorize outcomes. | Added §6.1 to `INDEPENDENT-VALIDATION-PROTOCOL.md`: written training-cutoff/prior-exposure and no-lookup attestation, A/B/C classification, opaque task IDs. If exposed, classify as (A). |
| Task re-identification | Major | `task.json` can include a title, context, population, source and outcome label. A validator can search for the experiment. | Use opaque IDs; remove names, URLs, authors and unique labels; require a no-lookup attestation. |
| Hash is not a trusted timestamp | Minor | A Git commit or SHA-256 is provenance, not proof of time. The custodian could backdate or leak. | State the limitation; use a third-party timestamp if a strong guarantee is needed. |
| Role separation is procedural | Minor | The protocol says no person holds both roles, but nothing enforces it. | Require signed role declarations and an auditor. |
| Zero threshold accepted | Fixed | `derive_truth(0.0, 0.0)` returned "positive"; a zero materiality threshold is degenerate. `score.py` now requires a finite, strictly positive threshold and refuses zero/NaN/inf; tests added. | Done in the 2026-12-15 correction commit. |
| `--allow-missing-as-abstain` | Minor | The flag can turn missing predictions into abstentions, which may hide incomplete submissions. | Require the default in confirmatory runs; report the flag. |
| No power calculation for 20 tasks | Minor | 20 tasks gives a wide Wilson interval; the protocol says so, but the success rule may be underpowered. | Report the interval and label a 20-task result descriptive if it does not meet the prespecified rule. |
| Scorer has no access control | Informational | Anyone with the three files can score; the package is not a secure enclave. | Treat it as a transparent scorer, not a security boundary. |

### 4.3 What the package would establish if executed

A successful (B) execution would establish that a decision procedure, applied
blind to outcome-free descriptions, anticipated the sign of real randomized
instructional contrasts better than a stated heuristic, on a specified task set,
with a stated uncertainty. That is a genuine, narrow piece of human evidence.

It would **not** establish that the procedure models learning or transfer, that
it works in another population or language, that it should guide a real school's
decision, that it is safe for children, or that it is causally identified beyond
the original experiments' designs.

---

## 5. The smallest meaningful E-TRIALS evaluation

If a custodian is willing, the smallest defensible exercise is a **(B) blinded
historical evaluation**, not (C).

### 5.1 Design

1. **Custodian.** E-TRIALS/ASSISTments team or an independent data steward.
   Holds `outcomes.json` and any restricted records. Hashes outcomes before
   predictions are collected.
2. **Task set.** 20 material two-arm randomized contrasts with a posttest
   outcome measured after the intervention. Prespecify eligibility, exclusions
   and the full list before seeing outcomes. Use the archive's named primary
   outcome.
3. **Task manifest.** Opaque IDs; arm descriptions; contrast stated as A minus B;
   outcome timing; population; constraints. Remove experiment names, authors,
   URLs and unique outcome labels.
4. **Predictor.** A human or a model that has not seen the task outcomes. If a
   model, require a training-cutoff and exposure attestation. If the model saw
   the archive, the design is (A).
5. **Freeze.** Custodian commits `H_task` and `H_out`; validator submits
   `predictions.json` and `H_pred`; only then does the custodian release
   `outcomes.json`.
6. **Scoring.** `validation_package/score.py`, with the prespecified threshold
   (default 2 pp) and the primary metric `accuracy_all` (abstentions as
   failures).
7. **Baselines.** Uniform; "more intensive arm is better"; published comparator
   (Model Human Learners) if the authors permit and the task format matches.
8. **Decision rule.** Success requires all of: `accuracy_all` ≥ 0.75; lower
   bound of the 95% Wilson interval > the simple heuristic's point estimate;
   confident wrong-sign rate ≤ 0.10 on material tasks. Otherwise inconclusive or
   negative, and published as such.
9. **Reporting.** Publish the task hash, prediction hash, threshold, full
   confusion matrix, per-task rows, exclusions and the A/B/C classification.
   State who had access to outcomes and when.

### 5.2 What it would and would not prove

It would prove that, on this 20-contrast historical task set, with this
predictor and this freeze, sign anticipation beat a stated heuristic. It would
not prove prospective validation, classroom effectiveness, transportability or
safety. If the predictor was trained on the archive, even the narrow claim is
contaminated and must be labelled (A).

### 5.3 Stop conditions

Stop and report a blocker if:

- No custodian can hold outcomes and honour the freeze.
- The task set cannot reach 20 eligible material contrasts.
- The only available data is public and the predictor has seen it.
- The terms forbid the required use.
- Role separation or an exposure attestation is impossible.

A documented blocker is an acceptable outcome. It is not a pass.

---

## 6. Verdict

| Candidate | Evidence type | What it can establish | Current status |
|---|---|---|---|
| E-TRIALS public archive | (A) by default; (B) only with a custodian and an unexposed predictor | Retrospective sign anticipation on a specified task set | Not used; no custodian |
| E-TRIALS custodian exercise | (B) if the predictor is unexposed; otherwise (A) | Narrow blinded historical evaluation | Not executed |
| Campus AI `learning-rate` | (A) | Observational replication of learning-rate regularity | Not used; licence unclear |
| Validation package example | Synthetic plumbing | That the scorer works | Executed on fabricated data only |
| Alpha visit | Relationship | Constraints, outcomes and feasibility questions | Logistics confirmed only |
| Rwanda co-design | Prospective, if approved | A locally led question and eventually a pilot | No contact, no approval |

**No candidate currently supplies human validation. The milestone remains
preparatory.** The E-TRIALS exercise is the cheapest route to a narrow (B)
result, but it is not prospective and it cannot be called independent validation
unless the predictor is provably unexposed and the custodian is genuinely
independent.

---

## 7. Required changes before any human-evidence claim

1. Add a training-data and no-lookup attestation to the validation protocol.
2. Require opaque task IDs and removal of re-identifying metadata.
3. Require a finite, strictly positive materiality threshold.
4. State the hash/timestamp limitation and the role-separation procedure.
5. Classify every result as (A), (B) or (C) in the report.
6. Do not describe a public-archive retrospective as prospective validation.
7. Do not describe a custodian's participation as endorsement or partnership.
