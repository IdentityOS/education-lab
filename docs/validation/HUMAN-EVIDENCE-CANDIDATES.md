# Human-evidence candidates

Prepared 2026-12-15. This document ranks **potential** sources of real,
independent human evidence. Nothing here has been accessed for modelling, and
no partner has agreed to anything. It exists so that the next cycle starts from
verified facts rather than optimism.

Access status was checked on 2026-12-15. Terms can change; re-check before use.

---

## Summary

| # | Candidate | What it can establish | Access | Status |
|---|---|---|---|---|
| 1 | E-TRIALS / ASSISTments randomized archive | Retrospective evaluation on real randomized contrasts | Public OSF node, restricted terms | Verified, not used |
| 2 | Campus AI `learning-rate` dataset | Learning-rate replication at scale | Public parquet, no licence found | Verified, observational only |
| 3 | University of Rwanda co-design | Prospective, locally led, context-valid question | Requires ethics and agreement | Contact not made |
| 4 | Alpha School visit (2027-03-04) | Constraints, outcomes and feasibility questions | Visit confirmed by Arsène only | No partnership |
| 5 | TutorGym / Apprentice Learner | Simulated-learner mechanism checks | Open source | Already integrated |

---

## 1. E-TRIALS / ASSISTments randomized experiment archive

**What it is.** A public OSF node (`https://osf.io/59shv/`,
doi:10.17605/OSF.IO/59SHV) containing processed data from randomized online
mathematics experiments, with `experiment_descriptions.csv`,
`experiment_conditions.csv`, `processed_experiment_data.csv` (~20 MB) and a
larger archive (~83 MB).

**Why it is the strongest candidate.** `experiment_conditions.csv` assigns named
arms per experiment (for example `control`, `treatment1`, …), and
`experiment_descriptions.csv` names an independent variable and a posttest
dependent variable. These are genuine randomized contrasts, not observational
correlations.

**What it cannot establish.** The outcomes are already public. A retrospective
evaluation is contaminated by prior exposure, cannot be called prospective
validation, and cannot be presented as an independent replication unless the
analysis plan was frozen by a third party who had not seen the outcomes.

**Terms.** ASSISTments Data Terms of Use (effective 2020-10-30): cite; no
commercial use; publish all outcomes openly; no re-identification; **no
redistribution**. A collaborator must obtain the data from the source.

**Next step.** Ask the E-TRIALS/ASSISTments team whether they will act as
custodian for a frozen, outcome-blind prediction exercise on a held-out subset.
If yes, use `validation_package/`. If no, treat the archive as exploratory only.

**Ethics.** Secondary analysis of de-identified public research data still
requires the source's terms and any applicable institutional review.

---

## 2. Campus AI `learning-rate` dataset

**What it is.** Public repository `Campus-edu-AI/learning-rate` with
`cleaned_df.parquet` (about 49 MB), reported as 1,796,929 interactions from
12,676 users and 567,012 knowledge components, March–July 2025, accompanying
Beauchesne et al. (AIED 2026, doi:10.1007/978-3-032-29744-0_5).

**What it can establish.** A retrospective check of whether the
"learning-rate regularity" finding replicates in a large commercial platform,
and whether simple knowledge-tracing baselines recover it.

**What it cannot establish.** There is no randomized intervention arm. It cannot
identify an instructional effect, cannot test a decision procedure's causal
accuracy, and cannot support any claim about which practice design is better.

**Licence.** No licence file was found in the repository at review time. Do not
redistribute or incorporate the data until terms are clarified in writing.

**Next step.** Clarify licence and permitted use with the authors. If permitted,
use it only for a clearly labelled observational replication, never as
intervention validation.

---

## 3. University of Rwanda co-design

**Who.** Dr. Theoneste Ntalindwa, University of Rwanda, College of Science and
Technology. Verified research on ICT-supported numeracy for children with
autism spectrum disorder and participatory design:

- doi:10.2196/21471, doi:10.2196/12176, doi:10.2196/28276 (JMIR family/child
  numeracy and digital support studies)
- doi:10.1007/s44217-025-00860-5 (Discover Education, 2025)

Related Rwandan education research, **not** by Ntalindwa and cited only as
context: Samuelson & Freedman (2010, doi:10.1007/s10993-010-9170-7), Bayley
(2022, doi:10.1016/j.ijedudev.2022.102642) and Sibomana et al. (2026,
doi:10.58197/9sasp385).

**What it could establish.** A locally led, context-valid research question, and
eventually a co-designed pilot with real learners — the only route to the
human-validation milestone.

**What it cannot establish yet.** Nothing. No contact has been made, no ethics
approval exists, and no data has been shared.

**Requirements before any approach.**
- A short, honest description of what we have and have not shown.
- Local co-ownership of the question, outcomes and publication.
- Rwanda National Ethics Committee and University of Rwanda approval as
  required; school, teacher, parent and child assent.
- Kinyarwanda/English materials, offline-first delivery, and no assumption of
  connectivity or devices.
- A named local principal investigator; we do not lead a study in a context we
  do not know.

**Next step.** Prepare a one-page concept note for a *conversation*, not a
proposal, and ask whether the research question is worth pursuing. Do not send
student data or ask for it.

---

## 4. Alpha School visit, 2027-03-04, 10:00 CST

**What is confirmed.** Arsène confirmed a visit to Alpha School on 4 March 2027
at 10:00 CST. That is logistics, not a research agreement.

**What is not confirmed.** No partnership, data access, student access, pilot,
endorsement or collaboration of any kind has been agreed. This document must not
be read as implying otherwise, and the visit must not be described publicly as a
partnership.

**What the visit could produce.**
- A better understanding of which outcomes the school actually cares about.
- Constraints on measurement, scheduling and consent.
- A named contact for a future, separately negotiated research conversation.

**What it must not produce.**
- Requests for identifiable student data.
- Any claim that our synthetic results predict their outcomes.
- Any public statement beyond "a visit took place".

See `docs/collaboration/ALPHA-MARCH-04-DEMO-PLAN.md`.

---

## 5. TutorGym / Apprentice Learner

**What it is.** Open-source simulated-learner and tutor testbeds (MacLellan et
al., EDM 2016; Weitekamp, Siddiqui & MacLellan, AIED 2025,
doi:10.1007/978-3-031-98420-4_26). Already integrated in IEL.

**What it can establish.** Whether a mechanism reproduces human *error
structure* or learning curves in a controlled task — a stronger check than our
binary-skill bank.

**What it cannot establish.** It is not human data. Agreement with a simulated
learner is not human validation.

**Next step.** Benchmark against Model Human Learners (MacLellan, 2025,
arXiv:2502.02456), which reports prediction of human A/B experiment outcomes. If
we cannot match it, say so.

---

## Ranking for the next cycle

1. **E-TRIALS custodian exercise** — highest evidence per unit of effort, if the
   terms and a custodian can be agreed.
2. **Rwanda co-design** — highest long-term value and the only path to a real
   pilot, but slow and dependent on partners.
3. **Model Human Learners benchmark** — cheapest honest comparator; do it before
   claiming any decision advantage.
4. **Campus AI replication** — useful observational check, not validation.
5. **Alpha visit** — relationship and question-finding, not evidence.

No candidate above currently supplies human validation. The milestone remains at
its previous score.
