# Research governance and open science

## Mission

IEL develops reproducible experimental environments for computational learners and educational research. IdentityOS is the persistent identity infrastructure; scientific learner mechanisms must be replaceable and independently testable. We seek to support, not replace, responsible human educational research. A long-term ambition is to contribute evidence to locally led educational innovation in Rwanda and elsewhere. No deployment date is promised.

## Research standards

- Distinguish engineering compatibility, descriptive behavioral fidelity, generalization, prediction of randomized interventions and actual educational effectiveness. Evidence for one is not proof of another.
- Define hypotheses, estimands, data partitions, outcome measures, practical margins, baselines and failure criteria before evaluation. Record seeds, software versions, dataset hashes and run commands. Preserve existing baselines and report regressions, not only improvements.
- Report positive, null, adverse and failed experiments. Keep unsuccessful research branches and their evidence discoverable. Do not silently delete inconvenient results, tune on held-out results and call them independent, or claim synthetic learners are validated children.
- Freeze predictions before independent outcomes are revealed; disclose prior outcome knowledge, unsupported interventions and missing trials. Use the appropriate randomization unit and uncertainty model. Hashes are integrity evidence, not proof of independence or timestamps.
- Separate hypothetical cognitive mechanisms from empirical evidence. Do not infer age, mental state, attention, motivation or causality from behavioral traces alone.
- Validate native IdentityOS continuity through actual SDK execution, checkpoint equivalence, isolated forks, reproducible process restarts and regression tests. Performance and correctness claims must specify the tested scale and configuration.
- Keep the core learner reference unchanged unless a separate predeclared comparison justifies promotion. Do not trade scientific accuracy for a more convincing demonstration.
- No real children, live educational intervention or production data without independent ethical, institutional, legal and local stakeholder approvals. Rwandan researchers, educators, families and communities should guide locally relevant questions; avoid assuming foreign dataset generalizability.
- Do not claim partnerships, affiliation, endorsement or approval absent explicit evidence.

## Public research record

For each experiment, publish or link its protocol, code revision, data provenance and terms, evaluation design, permitted aggregate results, all major failures, limitations, artifact hashes, conflicts of interest and contributor credits. Include access instructions for restricted datasets rather than copies. Maintain a corrections record if claims change.

## Maintainer review

Research PRs remain unmerged until reviewed for reproducibility, data rights, leakage, accuracy of claims, native compatibility where relevant and appropriate attribution. Infrastructure/governance changes are separate from research promotion. Reviewers should report evidence and dissent in public where safe; security/privacy findings are handled privately. Maintainers disclose material conflicts and decide with documented rationale. No contributor has to endorse a scientific result to contribute a correction.
