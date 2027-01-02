# IdentityOS Education Lab

[Run a paired prediction study with IdentityOS](docs/workbench/STUDIES.md)

[Visit the research website](https://identityos.github.io/education-lab/) · [v0.6.0-preview.2 release notes](docs/releases/iel-v0.6.0-preview.2.md) · [GitHub prerelease](https://github.com/IdentityOS/education-lab/releases/tag/iel-v0.6.0-preview.2)

Current research preview `iel-v0.6.0-preview.2` consolidates the research platform (PRs #39–#41 via #61–#63), the SD01/SB01–SB07 stack (#42–#54 via #64) and RM01/KR01/KR02/KM01/HCT01 (#56–#60 via #65). It preserves failed gates, synthetic-only limits and retrospective class-A human-data limits; no human validation, external reproduction or partnership is claimed. Alpha storage parity remains on `research/alpha-visit-frozen-demo` (`9a0cb41afd8972a8deaf4cfbcbc1029a67c77784`) and is cited in the journal without merging that branch.

Public research infrastructure for longitudinal learner modeling, controlled educational simulation and independent scientific validation, built around [IdentityOS](https://github.com/IdentityOS/IdentityOS).

Our long-term vision is to help researchers examine educational approaches before responsible human evaluation, eventually informing locally led educational innovation in Rwanda and elsewhere. IEL is not a validated substitute for students or classroom trials.

## Research reasoning and review

- [Research decision ledger: v0.1 through IEL-011](docs/RESEARCH_DECISION_LEDGER.md): recorded evidence, why each experiment mattered, trade-offs, alternative explanations, decisions and concrete reviewer questions. Includes dated corrections and independent-validation limits.
- [Original artifact provenance and publication audit](docs/reviews/2026-12-18-EVIDENCE-RETENTION.md): verified original execution archive hashes, retention status and remaining public verification limitations.
- [Evidence-first research cycle](RESEARCH_CYCLE.md) and [prospective decision record template](docs/RESEARCH_DECISION_TEMPLATE.md): required before and after every substantive run.
- [Annual roadmap](ROADMAP_2027.md) and [collaborator success framework](COLLABORATOR_SUCCESS.md).

## Research entry points

The default branch contains integrated research infrastructure. Historical research prototypes remain separately recoverable; they are not validated learner releases. See the [version catalog](docs/VERSIONS.md), [release policy](docs/RELEASE_POLICY.md), and [research workbench quick start](docs/workbench/HANDOFF.md).

- [v0.2 empirical reference and historical validation (PR #1)](https://github.com/IdentityOS/education-lab/pull/1)
- [v0.3 cognitive-state experiments (PR #2)](https://github.com/IdentityOS/education-lab/pull/2), [v0.3.1 (PR #4)](https://github.com/IdentityOS/education-lab/pull/4), [v0.3.2 (PR #5)](https://github.com/IdentityOS/education-lab/pull/5)
- [v0.4 modular cognition (PR #6)](https://github.com/IdentityOS/education-lab/pull/6)
- [TimeBack sandbox integration report](integrations/timeback/SANDBOX_REPORT.md) and [event adapter research (PR #10)](https://github.com/IdentityOS/education-lab/pull/10)
- [Empirical event projection (PR #11)](https://github.com/IdentityOS/education-lab/pull/11)
- [v0.5 intervention protocol and native identity bridge (PR #12)](https://github.com/IdentityOS/education-lab/pull/12)
- [Real-data native equivalence and independent validation handoff (PR #13)](https://github.com/IdentityOS/education-lab/pull/13)

- [Genuine Apprentice Learner and TutorGym engineering benchmarks (PRs #16](https://github.com/IdentityOS/education-lab/pull/16) and [#17)](https://github.com/IdentityOS/education-lab/pull/17)
- [IEL-001 retained state (#18)](https://github.com/IdentityOS/education-lab/pull/18), [IEL-002/003 fidelity and intervention contract (#20)](https://github.com/IdentityOS/education-lab/pull/20), [IEL-004 learner dynamics (#22)](https://github.com/IdentityOS/education-lab/pull/22)
- [IEL-005 acquisition mechanisms (#24)](https://github.com/IdentityOS/education-lab/pull/24), [IEL-006 selection effects (#26)](https://github.com/IdentityOS/education-lab/pull/26), [IEL-007 response-driven environments (#28)](https://github.com/IdentityOS/education-lab/pull/28), [IEL-008 interruption and censoring (#30)](https://github.com/IdentityOS/education-lab/pull/30)
- [IEL-009 prospective synthetic policy-effect recovery and transport challenge (#33)](https://github.com/IdentityOS/education-lab/pull/33): known-truth synthetic gate passed; reversed target mechanism caused wrong-sign prediction. No human validation or promotion. Numbered experiments are not learner version releases; learner versions remain through v0.5.

- [IEL-010 educational experiment discovery and fresh-bank confirmation (#35)](https://github.com/IdentityOS/education-lab/pull/35): exact immediate-assessment nonidentification examples, conditional synthetic design efficiency, failed prespecified efficiency and misspecification gates; no human validation.
- [IEL-011 guarded decision-sign confirmation and validation package](docs/research/IEL-011-FINDINGS.md): accuracy, nonidentification and abstention gates pass; safety gate fails at 11.76% wrong confident decisions when missing delayed outcomes are scored as failures, biasing both model and guard; no method in this benchmark is both accurate and safe. Adds a verified [literature review](docs/research/IEL-011-LITERATURE-REVIEW.md) and a standalone [independent-validation package](validation_package/README.md). No human validation.

- [Research Workbench v1](docs/workbench/HANDOFF.md): one-command synthetic reproduction, external learner adapter, retrospective E-TRIALS benchmark and [post-hoc audit](docs/workbench/BENCHMARK-AUDIT-2026-12-16.md). No prospective validation. [Independent researcher evaluation handoff](docs/validation/INDEPENDENT-RESEARCHER-EVALUATION.md): proposed reproduction task and outcome-custody design; no external evaluation yet.

Current evidence: historical behavioral benchmarks have mixed generalization; native IdentityOS persistence and branching have been verified in synthetic fixtures and real-data-calibrated populations including the completed 1,024-profile native tier ([exact equivalence report](https://github.com/IdentityOS/education-lab/blob/621ecf3b50811be4a569fd244d6514db93234d2b/NATIVE_EQUIVALENCE.md)). TimeBack accepted one synthetic test event; downstream analytics are not established. Independent prediction of randomized educational outcomes is not yet demonstrated. Consult the individual reports for exact conditions and limits.

## Collaborate

We welcome learning scientists, educators, statisticians, developers and independent replication. Open an issue with a research question or reproducibility report. See [CONTRIBUTING.md](CONTRIBUTING.md) and [RESEARCH_GOVERNANCE.md](RESEARCH_GOVERNANCE.md). Negative results matter as much as positive findings.

## License, credit and data

Original project software: [Apache-2.0](LICENSE). Original unrestricted documentation: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [LICENSING.md](LICENSING.md) for the precise scope and exclusions. Third-party data and restricted derivatives are **not** licensed by these grants.

We acknowledge ASSISTments, Worcester Polytechnic Institute, The ASSISTments Foundation, the E-TRIALS researchers, and IdentityOS and standards contributors. Full references and source-specific credit are in [ACKNOWLEDGMENTS.md](ACKNOWLEDGMENTS.md) and [CITATION.cff](CITATION.cff).

ASSISTments-dependent research follows the providers' noncommercial, nonredistribution, attribution, privacy and open-results terms. Read [DATA_POLICY.md](DATA_POLICY.md) before acquiring or using data. No student records, restricted artifacts or credentials belong in Git. No cited organization is claimed to endorse IEL.
