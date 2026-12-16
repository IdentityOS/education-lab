# Research closure: 2026-12-15

Status: **review and closure, not a new experiment cycle.**
Scope: IEL-010 (PR #35), IEL-011 (PR #37), the validation package, the
collaboration documents, the literature review, the readiness tracker and the
annual counts.
Constraints: no IEL-012, no new experiments, no restricted data, no contact, no
outreach, no merge, no force-push, no deployment, no publication of private
information.

This document is the top-level record. The detailed review is in
[`PR-35-37-REVIEW.md`](PR-35-37-REVIEW.md); the leakage audit is in
[`../validation/OUTCOME-LEAKAGE-AUDIT.md`](../validation/OUTCOME-LEAKAGE-AUDIT.md);
the readiness tracker is in [`../READINESS-TRACKER.md`](../READINESS-TRACKER.md).

---

## 1. Bottom line

The two PRs contain a real, reproducible synthetic benchmark with honestly
reported failed gates. They do **not** contain human validation, a classroom
result, a breakthrough or a partnership.

The supported conclusion is:

> **None of the eight evaluated methods satisfied both prespecified accuracy and
> safety criteria under the tested synthetic benchmark conditions.**

Three of five IEL-011 gates passed (accuracy, nonidentification, abstention); the
safety gate failed at 11.76% wrong confident signs against a 5% threshold, and
the efficiency-under-safety gate was undefined because no method qualified. The
failure is concentrated in one constructed world, S5, where 25% of delayed
outcomes are missing. The implementation scores those missing outcomes as
failures; the model and the guard therefore share the same downward bias. The
gate verdict is unchanged, but the broader claim that a contradiction guard
"cannot detect attenuation or bias" is not supported and has been corrected.

The official readiness score remains **5/8 (62.5%) provisional**, but only
**1/8** is fully achieved. The half-points are preparatory progress, not
validated outcomes. The annual target of 10 reproducible experiments is not met:
11 experiments are documented, but only 3 have public synthetic code and
committed/CI-regenerated artifacts sufficient for an independent rerun in this
review.

---

## 2. What was verified

### 2.1 Freeze and gate independence

- IEL-011 protocol and digest committed in `1a80247` before the confirmation
  commit; `confirm.py` refuses to run on a digest mismatch.
- The committed `results.json` records the frozen digest `56e76431…`; a fresh
  run reproduced the same digest and the same canonical content.
- G1–G5 are in the frozen protocol. No threshold was changed after execution.
- The G2 interval was corrected after execution from a misleading Wilson
  interval on "1 of 7 worlds" to a finite-simulation Monte Carlo interval for
  the mean over the seven fixed worlds (11.15–12.38%), with the between-world
  range (0.00–82.33%) reported separately. The point estimate, threshold,
  verdict and per-world rates are unchanged.
- IEL-010's D21 protocol precedes discovery; D21-B precedes the fresh-bank
  confirmation. D21-B explicitly labels sign MI an exploratory winner, not a
  prespecified method.

### 2.2 Numbers

| Claim | Verified value |
|---|---|
| G1 accuracy | 99.20% pooled; 100.00% M; 98.53% N |
| G2 safety | 11.76%; MC 95% interval 11.15–12.38%; range 0.00–82.33%; direct 0.05% |
| G3 efficiency under safety | no qualifying comparator; undefined |
| G4 nonidentification | 0.00% wrong on four certificate pairs |
| G5 abstention | 0.61% |
| Guarded learners | 645.3 |
| EIG learners | 106.2 (6.08× fewer) |
| Sign MI learners | 87.0 (7.42× fewer) |
| Historical savings vs EIG | −507.6% |
| Historical savings vs sign MI | −642.1% |
| S5 wrong-sign rate | 82.33% |
| Other six misspecified worlds | 0.00% wrong |
| IEL-010 discovery gates | accuracy pass; efficiency fail; certificate pass |
| IEL-010 H gates | accuracy pass; efficiency fail; wrong-sign pass; OOD wrong-sign pass |
| IEL-010 L gates | accuracy pass; efficiency pass; wrong-sign pass; OOD wrong-sign fail |
| IEL-010 L stress sign MI wrong | 30% |
| IEL-010 L stress direct wrong | 3.9% |
| IEL-010 audit abstention | 97.5% |

### 2.3 Reproduction

- IEL-011: fresh run in Python 3.12.3 / NumPy 2.3.5 / SciPy 1.17.0 reproduced
  every gate value exactly. The full-file hash changes because `results.json`
  contains `elapsed`; excluding `elapsed`, the canonical content hash is
  `b5cd0c1687a68d1e637416a2ee032af1ca66b827ce21997534081cbc8b25389d`, identical
  to the committed artifact.
- IEL-010: fresh discovery and confirmation runs reproduced the gate verdicts
  and headline numbers. A few table entries differ slightly due to
  floating-point path differences; no gate changes.
- Tests: IEL-011 15/15; validation package 15/15 (13 at review plus 2
  strict-positive-threshold tests); IEL-010 5/5.
- Dedicated CI: IEL-011 runs `49628937872` and `49628957605`; IEL-010 run
  `48487681858`. Both workflows re-run the science, not just lint.

### 2.4 CI caveat

The general `test` job in `ci.yml` runs `unittest discover` from the repository
root. The nested test directories are not Python packages, so the general job
does not run the research tests. The dedicated workflows do. A green general
`test` check must not be cited as evidence that the research tests passed.

---

## 3. The S5 correction (the main scientific change)

### 3.1 What the code does

`data_probability` multiplies the delayed probability by `1 - missing_delayed`
(0.75) and `simulate` draws a binomial count out of the **full batch of 16**.
A missing delayed outcome is therefore scored as an incorrect outcome, not
excluded. The model's likelihood and the guard's direct estimate both use the
same `k/16`, so both are biased downward by the same factor.

### 3.2 What the protocol says

The frozen protocol labels S5 "MCAR, ignored by the bank." That description is
internally inconsistent with the implementation. The protocol is frozen and its
digest is enforced; it has **not** been edited.

### 3.3 What is supported

- The S5 world, as implemented, produces an 82.33% wrong-sign rate.
- The prespecified G2 verdict (FAIL) stands.
- A guard that shares a biased scoring rule with the model inherits the bias.
- A non-contradiction rule can fail to veto a biased but modest contradiction.
- The 320-learner floor is underpowered for ~6 pp attenuated contradictions at
  the observed decision point.

### 3.4 What is not supported

- That "a contradiction guard built on the same outcome cannot detect
  attenuation or bias in that outcome" in general.
- That listwise-deleted MCAR or MNAR would reproduce the failure.
- That the guard is unsafe in real classrooms, or that the result generalizes
  beyond the constructed S5 mechanism.

### 3.5 What was changed

The findings, ledger, roadmap, README, website and collaboration documents now
say that S5 scores missing delayed outcomes as failures, that this is an
implementation assumption rather than listwise MCAR, and that the broader causal
claim is not established. The frozen experiment, gate, estimate and verdict are
unchanged. A listwise-deletion / MNAR / positive-agreement sensitivity is a
candidate for a future cycle, not a post-hoc change to this one.

---

## 4. Readiness reconciliation

The official eight milestones start at **5/8 (62.5%) provisional**. The full
tracker is in [`../READINESS-TRACKER.md`](../READINESS-TRACKER.md). The short
version:

| # | Milestone | Official | Strict achievement | Evidence |
|---|---|---|---|---|
| 1 | Reproducible research foundation | 1.0 | 1.0 | Public code, protocols, CI, tests, decision ledger, digests |
| 2 | Reliable scientific experiment-design method | 0.5 | 0.5 | Synthetic IEL-010/011; failed safety/efficiency gates; no human test |
| 3 | Independently held human validation | 0.5 | 0.0 | Validation package and protocol only; zero human data, no custodian, no independent validator |
| 4 | Alpha-ready reproducible demonstration | 0.5 | 0.5 | Synthetic demo and offline scorer; no Alpha-specific rehearsal |
| 5 | Confirmed Alpha visit and learning-science discussion | 1.0 | 0.5 | Visit confirmed 2027-03-04; discussion not yet held |
| 6 | Substantive mutually agreed academic collaboration | 0.5 | 0.0 | Draft proposals only; no contact, no agreement |
| 7 | Rwanda locally co-designed question or partnership | 0.5 | 0.0 | Framework and concept note only; no contact, no co-design |
| 8 | Concrete collaboration proposal with value, endpoints, next steps | 0.5 | 0.5 | Four drafts, validation protocol, demo plan; not individually reviewed or sent |

**Official total: 5.0/8 = 62.5%.** **Strict achievement: 1.0/8 = 12.5%**
(2.0/8 if the confirmed visit is counted as achieved). The half-points are
preparatory progress; they are not validated outcomes.

**Public reporting guidance.** Say "5/8 administrative readiness, 1/8 fully
achieved, no human validation." Do not say "62.5% validated" or "62.5% of the
way to a classroom result."

### 4.1 Annual counts

| Target | Current | Status |
|---|---|---|
| 10 documented reproducible experiments | 11 documented; 3 verified reproducible | Documented target met; reproducible target **not met** |
| 5 active mutually agreed collaborations | 0 | Not met |
| 2 manuscripts prepared/submitted | 0 | Not met |
| 1 independently reviewed institutional pilot plan | 0 | Not met |
| 1 external funding source pursued | 0 | Not met |
| 1 independent researcher able to run the tooling | 0 | Not met |

The 11 numbered experiments are IEL-001 through IEL-011. The 3 verified
reproducible experiments are IEL-009, IEL-010 and IEL-011: public synthetic code,
committed or CI-regenerated artifacts, and no restricted data. IEL-001 and
IEL-003 are additional public synthetic candidates on unmerged branches and were
not rerun in this review. IEL-002 and IEL-004–008 have code on unmerged branches,
but their headline results depend on restricted ASSISTments data and cannot be
independently reproduced without data access. This is the reconciliation of
"11 numbered vs 3 reproducible": the repository documents 11 experiments, but
only 3 currently meet the reproducibility bar used by the annual target.

---

## 5. Collaboration review

### 5.1 Alpha School

The only confirmed fact is logistics: **2027-03-04 (Thursday), 10:00 CST, 79
days from 2026-12-15**, recorded by Arsène. There is no partnership, pilot,
student access, data access, endorsement or collaboration agreement. The visit
is a listening and question-finding meeting. The one-page brief is
[`../collaboration/ALPHA-MEETING-BRIEF.md`](../collaboration/ALPHA-MEETING-BRIEF.md).

The existing proposal and demo plan are broadly sound but contained two
overbroad phrases about the guard detecting "mismeasurement"; both have been
corrected to the S5-specific mechanism.

### 5.2 Academic proposals

The four proposals are drafts, not agreements. The Ntalindwa citation list was
corrected: three of the seven DOIs were not his (Samuelson & Freedman 2010;
Bayley 2022; Sibomana et al. 2026). His verified work is the four DOIs
10.2196/21471, 10.2196/12176, 10.2196/28276 and 10.1007/s44217-025-00860-5.
The related Rwandan education papers are now cited separately as context.

The MacLellan/Model Human Learners proposal is the most important untested
comparator. It is correctly framed as a future benchmark, not a claimed
advantage. The Koedinger/learning-rate entry is a replication target, not a
collaboration request. No outreach has been sent.

### 5.3 Rwanda

The framework is a process document, not a study plan. The reviewed one-page
concept note is
[`../collaboration/RWANDA-CONCEPT-NOTE.md`](../collaboration/RWANDA-CONCEPT-NOTE.md).
It offers methods and engineering, invites the local team to replace the
question, and asks only for a conversation. It does not request data, students
or endorsement.

### 5.4 Outreach drafts

Reviewed, unsent drafts are in
[`../collaboration/OUTREACH-DRAFTS-2026-12-15.md`](../collaboration/OUTREACH-DRAFTS-2026-12-15.md).
They are marked **NOT SENT**. No contact was made.

---

## 6. Validation and leakage audit

The detailed audit is in
[`../validation/OUTCOME-LEAKAGE-AUDIT.md`](../validation/OUTCOME-LEAKAGE-AUDIT.md).
The key distinctions:

- **(A) Retrospective human benchmarking.** The analyst may have seen the
  outcomes; training/test leakage is possible. E-TRIALS public outcomes and
  Campus AI observational data fall here by default.
- **(B) Blinded historical-intervention evaluation.** A custodian holds outcomes;
  the predictor sees only outcome-free task descriptions; predictions are frozen
  before release. This is stronger than (A) but still retrospective.
- **(C) Prospective independent validation.** A new experiment is designed and
  run after the method is frozen; outcomes do not exist when predictions are
  made. None exists.

E-TRIALS is a public archive. A custodian can prevent *new* leakage, but cannot
un-see outcomes a model was trained on. Unless the model provably did not train
on the archive, or the task set is a temporal holdout after the model's cutoff,
an E-TRIALS exercise is (A) or at best (B), not (C). The validation package's
hash/timestamp provenance is procedural, not a trusted timestamp authority. The
protocol needs a training-data and no-lookup attestation.

The smallest meaningful E-TRIALS evaluation is a custodian-held, outcome-free,
20-contrast blinded historical evaluation with prespecified exclusions, simple
baselines and a frozen decision rule. It can support a narrow claim about sign
anticipation on that task set. It cannot support prospective validation or
classroom effectiveness.

---

## 7. Literature audit

The literature review is targeted, not systematic. Access depth is stated per
source: full text for Myung & Pitt (2009); abstract/metadata for most others;
metadata only for a few. No implementation was run. The review's citation
records were checked against OpenAlex, arXiv and OSF on 2026-12-15.

Corrections applied:

- The certificate is not a general impossibility proof; it is an exact
  nonidentification result for the four immediate-only pairs.
- Beauchesne et al. is 2026, not 2027/2026; the author list was corrected.
- Abdulsamad et al. includes Adrien Corenflos.
- The Ntalindwa misattributions were removed from the collaboration and
  validation documents.

The most important citation-depth limitation is that the Model Human Learners
paper (arXiv:2502.02456) was read at abstract level only. The review correctly
labels it the most important untested comparator; it does not claim to have
reproduced it.

---

## 8. Three priorities for 2026-12-16

1. **Finish the correction pass and update PR #37.** Commit the S5 erratum,
   citation fixes, benchmark qualifiers and canonical hash. Do not re-run the
   frozen experiment. Report PR #35 corrections separately.
2. **Obtain approval for one independent validation request.** Prepare the
   E-TRIALS custodian request and one academic request from the reviewed drafts.
   Send only with explicit maintainer approval. The goal is a written yes/no and
   a named custodian or reviewer, not a partnership.
3. **Rehearse the Alpha listening meeting and freeze the one-pagers.** Dry-run
   the 15-minute evidence segment with the corrected S5 wording; confirm
   logistics, attendees and claim boundaries. No new claims, no data request.

Do **not** start the Model Human Learners benchmark on 2026-12-16. It is a
future comparator, not a closure task.

---

## 9. Deliverables

Created or updated in this closure:

- `docs/reviews/2026-12-15-RESEARCH-CLOSURE.md` (this document)
- `docs/reviews/PR-35-37-REVIEW.md`
- `docs/validation/OUTCOME-LEAKAGE-AUDIT.md`
- `docs/collaboration/ALPHA-MEETING-BRIEF.md`
- `docs/collaboration/OUTREACH-DRAFTS-2026-12-15.md`
- `docs/collaboration/RWANDA-CONCEPT-NOTE.md`
- `docs/READINESS-TRACKER.md`
- Corrections to `docs/research/IEL-011-FINDINGS.md`,
  `docs/research/IEL-011-LITERATURE-REVIEW.md`,
  `docs/RESEARCH_DECISION_LEDGER.md`, `ROADMAP_2027.md`, `README.md`,
  `docs/index.html`, the collaboration documents and the validation package.

No merge, force-push, deploy, outreach or restricted-data access was performed.

---

## 10. Closure statement

The 2026-12-15 research cycle is closed for review. The synthetic benchmark is
reproducible; the negative result is preserved; the safety failure is narrowed to
a specific implementation assumption; the human-validation milestone is not
raised; and no collaboration is claimed. The next cycle should prioritize an
independent, human, randomized evaluation with an outcome the analyst does not
control, not another synthetic sweep.
