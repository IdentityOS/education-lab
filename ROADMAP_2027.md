# IEL annual roadmap: 2026-12-09 to 2027-12-09
Owner: IEL maintainer. Targets are proposed, not promises from partners. Track evidence, not activity. Review weekly and quarterly. Publish permitted results, including failures.

## December 2026: research foundation
- [x] Integrate genuine Apprentice Learner and TutorGym (draft PRs #16–17).
- [x] Execute matched state-ablation experiment twice, report null primary endpoint (#18).
- [x] Publish research journal and commitments (#19).
- [x] Execute exploratory human-learning fidelity baseline (#20; mixed outcomes).
- [x] Verify paired intervention pilot (#20); both arms at floor, no human-effect claim. [Execution](https://github.com/IdentityOS/education-lab/actions/runs/48361472229).
- [x] Audit six historical branch heads via synthetic-only CI: 182 test executions passed (7, 16, 24, 38, 46, 51 for PRs #1, #2, #4, #5, #6, #11 respectively). [Audit run](https://github.com/IdentityOS/education-lab/actions/runs/48361876185). Tests overlap across stacked revisions; this does not establish empirical reproduction or human validity.
- [x] Execute and repeat individual learning dynamics comparison (#22); broader history overdisperses learners and is not promoted.
- [x] Execute feature ablations and explicit knowledge-acquisition mechanisms (#24); global accuracy history drives school overdispersion in this model. Native synthetic BKT verification passed; no scientific promotion.
- [ ] Obtain independent authorized external cohort; candidate source and freeze protocol in #24. No external data acquired or scored.
- [x] Execute mastery-stopping sensitivity, bounded cross-skill and skill-specific acquisition (IEL-006, #26); selection can distort gain, no mechanism promoted.
- [x] Implement response-driven policy simulation and audit historical observation windows (IEL-007, #28); twice reproduced, mastery-only historical diagnostic fails.
- [x] Separate synthetic pause/resume, terminal causes and observation censoring; evaluate observable historical transitions (IEL-008, #30). Actual episode boundaries and causes remain unverified; rare-return argmax recall is zero.
- [x] Reconstruct and publish research decision ledger from v0.1 through IEL-008; record trade-offs and corrections, establish prospective decision record requirement.
- [x] Execute IEL-009 prospective known-truth intervention-effect recovery and target mechanism reversal (#33, draft). Synthetic gate passed; structural transport fails; no promotion or human validation.
- [x] Execute IEL-010 decision-focused experiment discovery and fresh-bank confirmation (#35); exact immediate-only counterexamples, participant savings conditional on synthetic bank, efficiency and transport gates fail.
- [x] Execute IEL-011 guarded decision-sign confirmation; accuracy, nonidentification and abstention gates pass, safety gate fails at 11.76% wrong confident decisions in a world where 25% of delayed outcomes are missing and scored as failures; in this benchmark no method is both accurate and safe. No promotion or human validation.
- [x] Publish outcome-free independent-validation package, custodian protocol and verified human-evidence ranking; no custodian, human outcomes or external validator secured. [Package](validation_package/README.md).
- [x] Build research workbench v1: unified registry, frozen configs, one-command reproduction of IEL-009/010/011, E-TRIALS retrospective benchmark, external pyBKT adapter and acceptance tests. [Workbench](../docs/workbench/README.md). No human validation or independent reproduction claimed.
- [ ] 2027-03-04 Alpha School visit: listening and question-finding only. No partnership, pilot, student access or data access has been agreed.
- [ ] Seek decision-relevant measurement and locally co-designed experiment specifications from willing educational partners; prioritize robust model checking and direct evidence before using model-based recommendations.
- [ ] Prioritize independent authorized timestamped cohort, outcome-free design, source-to-model mapping and independent custodian. No cohort acquisition or human scoring established.
- [ ] Separate unresolved calibration track: proper marginal-likelihood trait refit and refitted ablations with original unchanged 15-target gate. Rare-return ranking/calibration deferred pending appropriate evidence.
- [ ] Obtain independent review of matched human learning-curve protocol and suitable data.
- [ ] Begin collaborator success conversations; no partner named or assigned publicly without consent.

## January–March 2027: scientific validation
- [ ] Reproduce one established cognitive-model experiment using exact authorized artifacts and published protocol, or record missing prerequisites.
- [ ] Establish prespecified knowledge-component learning fidelity evaluation on independently held data with simple baselines and uncertainty.
- [ ] Design outcome-free intervention mapping, independent custodian and freeze procedure; score only supported contrasts.
- [ ] Release first technical report; include negative results.

## April–June: reusable platform
- [ ] External researcher reproduces at least one experiment without founder assistance.
- [ ] Publish documented interchangeable learner and environment interfaces and contribution pathway.
- [ ] Prepare first research manuscript for submission with consenting contributors and appropriate credit.
- [ ] Review collaborator outcomes and funding opportunities.

## July–September: locally led institutional collaboration
- [ ] Co-design a Rwanda-relevant research question with willing local researchers and educators.
- [ ] Prepare teacher-supervised pilot only with resources, applicable ethics, legal and institutional approvals.
- [ ] Pursue grant support or other compliant funding independent of restricted data commercialization.
- [ ] Develop offline-first prototype if locally identified as useful.

## October–December 9: accountability
- [ ] Publish annual research and collaborator impact report, including limitations and unmet targets.
- [ ] Prepare second manuscript for submission if scientifically warranted.
- [ ] Evaluate institutional pilot only if authorized and actually executed.
- [ ] Agree year-two priorities with active collaborators.

## Proposed annual quantitative targets
10 documented reproducible experiments; 5 active mutually agreed collaborations; 2 manuscripts prepared/submitted; 1 independently reviewed institutional pilot plan (execution conditional); 1 external funding source pursued toward sustainability; 1 independent researcher able to run our tooling. These targets are not scientific success thresholds and must not incentivize selective reporting. Count a reproduced run separately from a distinct experiment.

## Definition of done
Follow [RESEARCH_CYCLE.md](RESEARCH_CYCLE.md): diagnose the prior failure, investigate published evidence before implementation, test explicit hypotheses, and report the main remaining issue with sources for the next run.
An experiment is complete only when protocol, source revision, environment, actual result, provenance and limitations are recorded; required data review is done; no restricted records are published; tests and relevant artifacts are linked; public journal is updated with a reviewed finding or explicit reason not to publish. A passed infrastructure test is not scientific validation. Assign each open action an owner only by agreement. Keep personal contact records and private objectives out of this repository.
