# Outreach drafts — 2026-12-15

**Status: NOT SENT. No contact has been made. No email addresses are included.
These drafts require maintainer approval and a final fact-check before sending.**

The earlier proposals were written before the S5 mechanism audit and before the
Ntalindwa citation check. These drafts use the corrected wording: missing delayed
outcomes in S5 were scored as failures, not "MCAR ignored by the bank"; and only
the four verified Ntalindwa DOIs are attributed to him.

Each draft states what we ask, what we offer, what we do not claim, and the
verification still needed.

---

## 1. Dr. Theoneste Ntalindwa — University of Rwanda

**Verification note.** University of Rwanda, College of Science and Technology.
Verified work on ICT-supported numeracy for children with autism spectrum
disorder and participatory design:
doi:10.2196/21471, doi:10.2196/12176, doi:10.2196/28276,
doi:10.1007/s44217-025-00860-5. Three DOIs in the earlier draft are **not** his:
Samuelson & Freedman (2010, doi:10.1007/s10993-010-9170-7), Bayley (2022,
doi:10.1016/j.ijedudev.2022.102642) and Sibomana et al. (2026,
doi:10.58197/9sasp385). They are related Rwandan education research and may be
cited separately as context, never as his work. No email address is included;
send through the institutional contact after review.

**Subject:** A conversation about locally led numeracy research in Rwanda

**Body:**

> Dear Dr. Ntalindwa,
>
> I am writing to ask for a short conversation, not to propose a study. I lead a
> small open research project on instructional decision-making. We have built a
> reproducible synthetic benchmark, and most of our results are negative: a
> model-based method that looks efficient in constructed worlds becomes
> confidently wrong under structural misspecification, and a safety guard that
> fixes part of that failure costs several times more learners and still fails
> when missing delayed outcomes are scored as failures. We have no human
> validation and no classroom result.
>
> We are not asking for data, students, endorsement or a partnership. We are
> asking whether a locally led, co-designed numeracy question is worth
> discussing, and if so, what question your team would choose. Your published
> work on ICT-supported numeracy for children with autism spectrum disorder and
> on participatory design is directly relevant to how such a question should be
> framed; we would rather learn from it than arrive with a protocol.
>
> If a 30-minute conversation is possible, I would welcome it. I can send a
> one-page concept note in advance. It states what we have and have not shown,
> offers methods and engineering rather than a question, and invites you to
> replace the question entirely. If the answer is no, that is a useful answer
> and I will record it.
>
> With respect,
> [Name]
> [Project]

**Attachments:** `docs/collaboration/RWANDA-CONCEPT-NOTE.md` (one page), after
internal review.

**What we would not claim:** that our models work for Rwandan learners, that
English-language instruments are appropriate, or that a synthetic benchmark
transfers.

---

## 2. E-TRIALS / ASSISTments — custodian request

**Verification note.** Public OSF node `https://osf.io/59shv/`,
doi:10.17605/OSF.IO/59SHV, created 2021-09-29. It contains processed data from
randomized online mathematics experiments, with condition definitions and
posttest outcomes. Terms of use: cite; no commercial use; publish all outcomes
openly; no re-identification; no redistribution. A collaborator must obtain the
data from the source. The outcomes are public; a custodian can prevent new
leakage but cannot un-train a model that has seen the archive.

**Subject:** Custodian request for a frozen, outcome-free prediction exercise

**Body:**

> Dear E-TRIALS / ASSISTments team,
>
> I am writing to ask whether your team would consider acting as custodian for a
> small, prespecified prediction exercise using a held-out subset of the
> randomized experiments in the E-TRIALS archive. We would not receive the raw
> data.
>
> The exercise is deliberately narrow. A validator receives outcome-free
> descriptions of two-arm instructional contrasts, predicts the sign of the
> delayed posttest difference or abstains, and submits predictions before the
> outcomes are released. A custodian holds the outcomes and releases them only
> after the predictions are frozen. A standalone, standard-library scorer
> produces the report. The protocol, schemas and scorer are in
> `validation_package/` and `docs/validation/INDEPENDENT-VALIDATION-PROTOCOL.md`.
>
> We are not asking for an endorsement, authorship or a partnership. We are
> asking whether the custodian model is feasible under your terms. If it is not,
> we would be grateful for a different form of independent review, or a clear
> no. A no is a recorded blocker, not something we would work around.
>
> The exercise would be reported as a blinded historical evaluation, not as
> prospective validation. We would publish the result, including a negative one,
> and we would not identify individual records or re-identify participants.
>
> Would you be willing to discuss whether this is feasible?
>
> Sincerely,
> [Name]
> [Project]

**Attachments:** validation protocol, package README, one-page task manifest
example (fabricated), and the prespecified analysis plan.

**What we would not claim:** that a retrospective analysis of public outcomes is
prospective validation, or that your participation is endorsement.

---

## 3. Prof. Christopher J. MacLellan — Model Human Learners comparator

**Verification note.** The Apprentice Learner architecture (MacLellan, Harpstead,
Patel & Koedinger, EDM 2016), TutorGym (Weitekamp, Siddiqui & MacLellan, AIED
2025, doi:10.1007/978-3-031-98420-4_26), and Model Human Learners (MacLellan,
2025, arXiv:2502.02456). The Model Human Learners paper was read at abstract
level only; we have not run it. Affiliation and current contact must be
confirmed from the paper before sending. Do not claim we have benchmarked
against it.

**Subject:** Question about Model Human Learners as a comparator on an
outcome-free task set

**Body:**

> Dear Professor MacLellan,
>
> I have been reading your work on the Apprentice Learner architecture, TutorGym
> and Model Human Learners. Model Human Learners is the closest existing method
> to the question we are working on: whether a computational model can help
> choose an instructional experiment before the outcome is known.
>
> We have a small, open, synthetic benchmark for decision-focused experiment
> design. It has mostly negative results, and we have not tested it against
> Model Human Learners. I am not writing to claim an advantage. I am writing to
> ask a narrow question: is the task format in `validation_package/` compatible
> with running Model Human Learners as a comparator? The tasks are outcome-free
> descriptions of two-arm contrasts; the scorer is standalone and
> standard-library only.
>
> If it is compatible and you are willing, we would run the comparator, publish
> both methods including if Model Human Learners wins, and credit any
> comparator work you contribute. If it is not compatible, or if you would
> rather not, a short no is useful and we will record it.
>
> We have not asked for co-authorship before doing the work. We would rather
> test the comparator first and then discuss whether a collaboration makes
> sense.
>
> Sincerely,
> [Name]
> [Project]

**Attachments:** package README, task schema, synthetic example, and a one-page
description of the decision task.

**What we would not claim:** that our method is novel, that it beats Model Human
Learners, or that the task format is compatible before the authors confirm it.

---

## 4. Prof. Kenneth R. Koedinger — HOLD, do not send

**Status: no draft. Do not send.**

The learning-rate regularity is a **benchmark target**, not a collaboration
request. The immediate task is to reproduce the published summary statistics on
public data (licence permitting) and report agreement or disagreement. The Lee
et al. (2026) sensitivity paper is a caution, not a refutation.

Send nothing until we have a specific, reproducible finding. If we then write,
the ask should be narrow: whether our replication matches their definition of
the estimand, and whether a particular sensitivity changes the conclusion. Do
not ask for data, endorsement or co-authorship.

---

## 5. What changed from the earlier proposals

- The Ntalindwa citation list now contains only his four verified DOIs. The
  other three are cited separately as related Rwandan education research.
- The S5 wording now says missing delayed outcomes were scored as failures, not
  "MCAR ignored by the bank." The broader "guard cannot detect mismeasurement"
  claim is removed.
- The E-TRIALS draft explicitly classifies the exercise as a blinded historical
  evaluation, not prospective validation, and asks for a custodian rather than
  data.
- The MacLellan draft asks a narrow compatibility question and does not claim a
  benchmark result.
- The Koedinger entry is a hold, not an outreach.

---

## 6. Send checklist

Before any draft is sent:

- [ ] Maintainer approval.
- [ ] Final fact-check of names, affiliations and DOIs.
- [ ] No email addresses, student data or private information in the repository.
- [ ] The recipient's terms and contact preferences are respected.
- [ ] The draft does not claim a partnership, endorsement or validation.
- [ ] A no-response or no is recorded as an outcome, not hidden.
