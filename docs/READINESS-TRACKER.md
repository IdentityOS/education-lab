# IEL readiness tracker

Status: **provisional, 2026-12-16.** This is an administrative progress record,
not a scientific validation score and not a claim about classrooms.

Owner: IEL maintainer. Review cadence: weekly, with a dated change log.
Related: [`ROADMAP_2027.md`](../ROADMAP_2027.md),
[`docs/RESEARCH_DECISION_LEDGER.md`](RESEARCH_DECISION_LEDGER.md),
[`docs/reviews/2026-12-15-RESEARCH-CLOSURE.md`](reviews/2026-12-15-RESEARCH-CLOSURE.md).

---

## 1. Scoring rubric

The eight milestones are fixed. Each is scored on a three-point scale:

- **0** — no evidence, or the milestone requires an executed outcome that does
  not exist.
- **0.5** — preparatory or partial work exists and is documented, but the
  milestone's outcome is not independently verified.
- **1** — the milestone's outcome exists and is verified by evidence in the
  repository or by an external party.

Half-points are **preparatory progress**, not validated outcomes. A score of
5/8 does not mean 62.5% of a classroom result; it means two milestones receive full administrative credit and six receive partial credit; this is not scientific validation.

---

## 2. Official provisional score: 5/8 (62.5%)

| # | Milestone | Official | Strict | Evidence | What would change it |
|---|---|---|---|---|---|
| 1 | Reproducible research foundation | **1.0** | **1.0** | Public repository; prospective protocols; decision ledger; protocol digests; dedicated CI; tests; workbench with one-command reproduction of IEL-009/010/011; no restricted data in public artifacts. | A failed independent reproduction of the core synthetic results. |
| 2 | Reliable scientific experiment-design method | **0.5** | **0.5** | IEL-010 and IEL-011 synthetic benchmarks; exact nonidentification certificates; failed safety/efficiency gates. No human test. | A method that passes prespecified accuracy and safety gates on a held-out, independent evaluation. |
| 3 | Independently held human validation | **0.5** | **0.0** | Validation package, custodian protocol and human-evidence ranking exist. Class-A retrospective human benchmark and proposed evaluation handoff; no custodian, no independent validator, no independently scored human intervention. | An executed (B) or (C) evaluation with a custodian and frozen predictions. |
| 4 | Alpha-ready reproducible demonstration | **0.5** | **0.5** | Executable workbench demo, synthetic experiments, offline scorer, demo plan and one-pagers. No Alpha-specific rehearsal, no live test at Alpha, no Alpha data. | A rehearsed, Alpha-specific demonstration that the school has seen and discussed. |
| 5 | Confirmed Alpha visit and learning-science discussion | **1.0** | **0.5** | Visit confirmed: 2027-03-04 (Thursday), 10:00 CST, 78 days from 2026-12-16. The discussion has not yet happened. | The visit occurs and a learning-science discussion is recorded. |
| 6 | Substantive mutually agreed academic collaboration | **0.5** | **0.0** | Individualized outreach and proposals; no mutually agreed collaboration or co-authored work. | A written, mutually agreed collaboration with a named academic partner. |
| 7 | Rwanda locally co-designed question or partnership | **0.5** | **0.0** | Framework, concept note and introductory outreach; no agreed local question, co-design or ethics approval. | A locally led question or partnership agreed with a Rwandan institution. |
| 8 | Concrete collaboration proposal with value, endpoints and next steps | **0.5** | **0.5** | Reviewed proposals, outreach, demo plan and concrete independent-evaluation handoff. No agreed next step with an external recipient yet. | A reviewed, individualized proposal with a named recipient and agreed next step. |

**Official total: 5.0/8 = 62.5%.**
**Strict evidence score: 3.0/8 = 37.5%.**
**Fully achieved milestones: 1/8 = 12.5%** (2/8 = 25% if the confirmed visit is
counted as fully achieved).

### Public reporting guidance

Use: **"5/8 administrative readiness; 1/8 fully achieved; no human validation."**

Do not use: "62.5% validated", "62.5% of the way to a classroom result", or
"human validation is half done". Milestone 3 is preparatory only.

---

## 3. Verified annual counts

Targets are from [`ROADMAP_2027.md`](../ROADMAP_2027.md). They are proposed, not
promises from partners.

| Target | Current | Status | Note |
|---|---|---|---|
| 10 documented reproducible experiments | 11 documented; 3 verified reproducible | Documented target met; reproducible target **not met** | See §4. |
| 5 active mutually agreed collaborations | 0 | Not met | Alpha visit is logistics only; proposals and outreach do not establish agreements. |
| 2 manuscripts prepared/submitted | 0 | Not met | Reports and protocols only; no manuscript draft. |
| 1 independently reviewed institutional pilot plan | 0 | Not met | Validation protocol is not independently reviewed; no institutional pilot plan. |
| 1 external funding source pursued | 0 | Not met | No funding application or source identified. |
| 1 independent researcher able to run the tooling | 0 | Not met | No external person has reproduced the tooling. |

Workbench v1 adds the following, without changing any target above:

- **1 retrospective human-data benchmark executed** over 44 externally run
  experiments (73 unique contrasts; class A). Not an intervention evaluation and
  not human validation of an IEL method.
- **1 external learner integration** (`pyBKT` 1.5.0, MIT) executed through the
  common interface on a synthetic fixture. Not an external researcher
  reproduction and not a validated model of children.
- **3/3 synthetic experiments reproducible by one command** (IEL-009/010/011),
  with config digests, manifests and output hashes.
- **0 independent human validations**, **0 IEL interventions evaluated with human
  outcomes**, **0 external researcher reproductions**.

The "10 documented reproducible experiments" target conflates two things:
documentation and independent reproducibility. The repository has 11 documented
experiments; only 3 currently meet the reproducibility bar used here. Keep the original combined target unchanged; documentation alone does not meet it.

---

## 4. Experiment reproducibility audit (IEL-001–IEL-011)

Reproducibility tiers:

- **R1** — public synthetic code, committed or CI-regenerated artifacts, no
  restricted data, and a documented command. An independent person can rerun the
  headline result.
- **R2** — code exists, but the headline result needs restricted data or an
  external service. A synthetic subcomponent may be R1.
- **R3** — report only; no runnable artifact at a stable revision.

| ID | Experiment | Evidence | Code / artifact location | Tier | Verified in this review? |
|---|---|---|---|---|---|
| IEL-001 | Retained versus reset ablation | S, E | `research/experiment-001-retained-state` branch; workflow | R1 candidate | No — unmerged branch, not rerun |
| IEL-002 | Population learning-curve fidelity | H | `research/iel-002-003-fidelity-interventions` branch | R2 | No — restricted ASSISTments data |
| IEL-003 | Paired intervention contract | S, E | `research/iel-002-003-fidelity-interventions` branch | R1 candidate | No — unmerged branch, not rerun |
| IEL-004 | Individual dynamics | H | `research/iel-004-individual-dynamics` branch | R2 | No — restricted data |
| IEL-005 | Ablation and knowledge acquisition | H, E | `research/iel-005-knowledge-acquisition` branch | R2 | No — restricted data |
| IEL-006 | Selection bias and bounded influence | S, H | `research/iel-006-selection-dynamics` branch | R2 | No — restricted data |
| IEL-007 | Response-driven instructional environment | S, H | `research/iel-007-policy-environment` branch | R2 | No — restricted data |
| IEL-008 | Behavioral persistence and censoring | S, H | `research/iel-008-interruptions` branch | R2 | No — restricted data |
| IEL-009 | Policy-effect recovery | S | `research/iel009`; `frozen.json`, `scored.json`, tests; workbench `reproduce` | R1 | **Yes** — all six gates reproduced and agree with the archive (2026-12-15) |
| IEL-010 | Decision-focused experiment discovery | S | PR #35; `research/iel010`; dedicated CI | R1 | **Yes** — gates and headline numbers reproduced |
| IEL-011 | Guarded decision-sign design | S | PR #37; `research/iel011`; dedicated CI | R1 | **Yes** — every gate value reproduced; canonical content hash identical |

| ETRIALS-RETRO-1 | E-TRIALS retrospective human benchmark | H (A) | `workbench/human`; frozen protocol; aggregate results; workbench `human` | R1 | **Yes** — executed 2026-12-15; hashes verified; no raw rows stored |

**Counts:** 11 documented; 3 R1 verified (IEL-009, IEL-010, IEL-011); 2 R1
candidates on unmerged branches (IEL-001, IEL-003); 6 R2 (IEL-002,
IEL-004–008). The E-TRIALS benchmark is an additional R1 artifact, but it is a
retrospective benchmark over experiments run by others, not a twelfth IEL
intervention and not evidence for any IEL method. This is the reconciliation of
"11 numbered vs 3 reproducible."

A note on IEL-001 and IEL-003: they are public synthetic experiments with
dedicated workflows, but they live on unmerged branches and depend on pinned
external TutorGym/Apprentice Learner sources. They were not rerun in this review,
so they are R1 candidates, not verified R1. If the maintainer accepts them, the
verified reproducible count would be at most 5/10, still short of the target.

---

## 5. What is not counted

- A passing unit test is not an experiment.
- A reproduced run is not a distinct experiment.
- A synthetic benchmark is not human validation.
- A confirmed visit is not a partnership.
- A draft proposal is not an agreement.
- A public archive is not a custodian arrangement.
- A citation is not an endorsement.
- A green general CI check is not scientific validation, even now that CI runs
  the nested research tests explicitly.

---

## 6. Change log

| Date | Change | Reason |
|---|---|---|
| 2026-12-15 | Initial reconciled tracker: official 5/8; strict 3/8; 1/8 fully achieved; annual counts; experiment audit. | Close the 2026-12-15 cycle without starting IEL-012. |
| 2026-12-15 | Added S5 mechanism correction to the evidence notes for milestone 2. | The S5 implementation scores missing outcomes as failures; the gate verdict is unchanged but the causal claim is narrower. |
| 2026-12-15 | Corrected Ntalindwa citations in collaboration documents. | Three DOIs were not his. |
| 2026-12-15 | Workbench v1 added: unified registry, reproducible IEL-009/010/011, E-TRIALS retrospective benchmark, pyBKT adapter, acceptance tests. Scores unchanged. | Executable tooling is milestone-1 evidence and milestone-4 preparation, not human validation or an Alpha rehearsal. |

| 2026-12-16 | Active IEL-010/011/workbench stack integrated; aggregate benchmark reanalysis and external evaluation handoff prepared. Official 5/8; strict 3/8 unchanged. | [Audit](workbench/BENCHMARK-AUDIT-2026-12-16.md) and [evaluation handoff](validation/INDEPENDENT-RESEARCHER-EVALUATION.md). Raw-source audit and external participation remain blocked. |
| 2026-12-16 | Research-platform expansion prepared on a stacked branch: extensible plugin interface, native persistent synthetic populations, frozen synthetic A/B/C protocol with separate development/confirmation populations and recorded gates, durable jobs with cancellation/recovery, verified export, reproduction comparison and local browser workflow with tests and screenshots. Official **5/8 administrative; strict 3/8; 1/8 fully achieved unchanged**. | [Platform docs](workbench/PLATFORM.md), [reproducibility notes](workbench/REPRODUCIBILITY.md). This is milestone-1/4 preparatory tooling only: 0 external researcher reproductions, 0 human validations, 0 collaborations, 0 classrooms. It does not upgrade any rubric score or annual target. |
| 2026-12-17 | EOD consolidation: merged research platform #41 and all pending study PRs (#39–#60 via #61–#65), added journal/ledger reconciliation and preview.2 release notes. SD01/SB/RM01/KR01/KR02/KM01 synthetic gates and failures preserved; HCT01 retrospective human-data gate failed; Alpha storage parity is engineering evidence only on an unmerged branch. Official **5/8 administrative; strict 3/8; 1/8 fully achieved unchanged**. | [EOD closure](reviews/2026-12-17-EOD-CLOSURE.md), [release notes](releases/iel-v0.6.0-preview.2.md). No independent custodian, external reviewer, human intervention validation, agreed collaboration, manuscript or rehearsal occurred; no score or annual target changes. |

Future changes require a dated entry and a link to the evidence. Do not upgrade a
score because work was done; upgrade it only when the milestone's outcome exists
and is verified.
