# Academic collaboration proposals

Prepared 2026-12-15. These are **draft approaches for a conversation**, not
agreements. No contact has been made, and no named person has agreed to
anything. Affiliations were checked against published records on 2026-12-15;
re-verify before sending anything.

Each entry states: what we would ask, what we would offer, what we would not
claim, and the first concrete step.

---

## 1. University of Rwanda — Dr. Theoneste Ntalindwa

**Verified basis.** University of Rwanda, College of Science and Technology.
Published work on ICT-supported numeracy for children with autism spectrum
disorder and participatory design:
doi:10.2196/21471, doi:10.2196/12176, doi:10.2196/28276,
doi:10.1007/s44217-025-00860-5.

Related Rwandan education research, **not** by Ntalindwa and cited only as
context: Samuelson & Freedman (2010, doi:10.1007/s10993-010-9170-7), Bayley
(2022, doi:10.1016/j.ijedudev.2022.102642) and Sibomana et al. (2026,
doi:10.58197/9sasp385).

**Ask.** A 30-minute conversation about whether a locally led, co-designed
numeracy study is worth pursuing, and if so, what question the local team would
choose. We are not asking for data, students or endorsement.

**Offer.**
- Open, reproducible tooling and a standalone scoring package.
- Honest documentation of failure, including our synthetic results.
- Engineering support for offline-first delivery if the local team identifies it
  as useful.
- Co-authorship and local ownership of the question, protocol and publication.

**What we would not claim.** That our models work for Rwandan learners, that
English-language instruments are appropriate, or that a synthetic benchmark
transfers. We would not arrive with a fixed protocol and ask for consent to run
it.

**Constraints to respect.** Kinyarwanda/English materials; offline-first;
device and connectivity limits; Rwanda National Ethics Committee and University
of Rwanda approvals; school, teacher, parent and child consent; community
ownership. No extraction of data for external analysis without a written
agreement.

**First step.** A one-page concept note describing the failure we are trying to
address and three candidate questions, explicitly inviting replacement. Send
only after internal review; do not attach student data or unpublished partner
information.

**Why this is first.** It is the only route to a real, context-valid pilot and
to the human-validation milestone. It is also the slowest and most dependent on
partners, so it should start now and not be rushed.

---

## 2. E-TRIALS / ASSISTments — custodian request

**Verified basis.** Public OSF node `https://osf.io/59shv/`,
doi:10.17605/OSF.IO/59SHV, with randomized experiment descriptions, condition
definitions and processed outcome data. Terms of use: cite, no commercial use,
publish all outcomes, no re-identification, **no redistribution**.

**Ask.** Whether the team would act as **custodian** for a frozen,
outcome-blind prediction exercise on a held-out subset of experiments, using
`validation_package/`. We would not receive the raw data.

**Offer.**
- A prespecified protocol (`docs/validation/INDEPENDENT-VALIDATION-PROTOCOL.md`).
- A standalone scorer they can audit.
- Public reporting of negative results.
- No claim of endorsement; the team's role is described factually.

**What we would not claim.** That a retrospective analysis of already-public
outcomes is prospective validation. It is not.

**Constraints.** Their terms govern; the custodian keeps the data; only
aggregate outcomes are released; no de-anonymisation or linkage.

**First step.** Ask whether the custodian model is feasible, and if not, whether
they would prefer a different form of independent review. A "no" is a recorded
blocker, not a failure to hide.

---

## 3. Apprentice Learner / TutorGym / Model Human Learners — C. J. MacLellan

**Verified basis.** The Apprentice Learner architecture (MacLellan, Harpstead,
Patel & Koedinger, EDM 2016), TutorGym (Weitekamp, Siddiqui & MacLellan, AIED
2025, doi:10.1007/978-3-031-98420-4_26), and Model Human Learners (MacLellan,
2025, arXiv:2502.02456), which reports predicting the outcomes of human A/B
experiments. Affiliation and current contact to be confirmed from the papers
before any approach.

**Ask.** Whether Model Human Learners can be run as a **comparator** on the same
outcome-free task set, and whether the authors would review our protocol for
fairness.

**Offer.**
- A reproducible task format and scorer.
- Public reporting of both methods, including if Model Human Learners wins.
- Credit and co-authorship for any comparator work they contribute.

**What we would not claim.** That our method is novel, or that it beats Model
Human Learners. We have not tested it. The literature review explicitly flags
this as the most important untested comparator
(`docs/research/IEL-011-LITERATURE-REVIEW.md`, §8.4).

**First step.** Read the paper and its code carefully; then ask a narrow
question about whether the task format is compatible. Do not ask for
co-authorship before doing the work.

---

## 4. Learning-rate regularity — replication and sensitivity

**Verified basis.** Koedinger, Carvalho, Liu & McLaughlin (2023), PNAS,
doi:10.1073/pnas.2221311120; Simpson, Norberg & Fancsali (2024), EDM,
doi:10.5281/zenodo.12729850; Lee et al. (2026), ACM L@S,
doi:10.1145/3774398.3811619; Beauchesne et al. (2026), AIED,
doi:10.1007/978-3-032-29744-0_5.

**Ask.** Nothing yet. This is a **benchmark target**, not a collaboration
request. The immediate task is to determine whether our learner models reproduce
the reported regularity and whether the Lee et al. sensitivity critique changes
the conclusion.

**Offer.** A public replication attempt with code, including a negative result.

**What we would not claim.** That the regularity is false, or that our model
explains it. The 2026 sensitivity paper is a caution, not a refutation.

**First step.** Reproduce the published summary statistics on public data
(`Campus-edu-AI/learning-rate`, licence permitting) and report agreement or
disagreement. Only then approach authors, with a specific finding.

---

## Ordering and honesty

1. **Rwanda co-design** — start now; longest lead time; highest value.
2. **E-TRIALS custodian** — cheapest real human evidence, if terms allow.
3. **Model Human Learners comparator** — do the work before claiming advantage.
4. **Learning-rate replication** — a benchmark, not a partnership.

No approach should describe a visit, a conversation or a citation as an
endorsement. A refusal is recorded, not concealed.
