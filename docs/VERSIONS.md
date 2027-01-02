# IEL version catalog and recovery guide

Versioning separates integrated repository releases (iel-v*) from historical learner versions (v0.2–v0.5) and experiment identifiers (IEL-001–011). None of the historical models is a validated classroom substitute. Full source commits below are the immutable recovery identifiers; branch names and PR heads may move.

## Integrated research preview

- **iel-v0.6.0-preview.3 — Provenance and publication-audit documentation follow-up** (proposed; not yet released). Source integration: PR #69 squash commit `a2cd0f74b61013c1562318d3ef6f91772db4d8e1`, based on main `582e3695815024f48ea562c759080bab28ff5ad1`. Adds a public artifact-retention audit, links it from README and the research journal, and pins historical evidence links without changing experiments or their results. The 49 original Actions archives are documented as SHA-256 and ZIP-integrity checked; GitHub currently lists 49 unexpired Actions artifacts with expirations between 2027-03-09 and 2027-03-18. Two additional backup copies are private and are not published. Redistribution remains withheld pending source-specific review. No scientific gate, readiness milestone or human-validation claim changes. This entry becomes an actual release only after this catalog/release-note PR is reviewed, integrated, verified and tagged at its exact resulting main SHA.

- **iel-v0.6.0-preview.2 — Consolidated research preview** (published prerelease 2026-12-18; tag targets verified main `2a9a5b493a2ebfaae58930197b2fb67e3e0447d5`). [Release notes](releases/iel-v0.6.0-preview.2.md), [GitHub prerelease](https://github.com/IdentityOS/education-lab/releases/tag/iel-v0.6.0-preview.2). Consolidates PRs #39–#41 (via #61–#63), #42–#54 (via #64) and #56–#60 (via #65) after `f10262500af62331f99934c3eeaac713774ef78b`. Adds the extensible local-first research platform with durable jobs, cancellation/recovery and verified export; SD01, SB01–SB07, RM01, KR01, KR02, KM01 and HCT01; and the public journal/ledger reconciliation. Original source commits and failed gates are preserved. Evidence classes: synthetic engineering (SD01, SB01 synthetic, SB03–SB07 synthetic parts, RM01, KR01, KR02, KM01), retrospective public human data class A (SB02, SB04–SB07 public analyses, HCT01), and equal-information storage parity (Alpha branch only, not merged). No human validation, external reproduction, partnership or readiness promotion. The tag remains fixed at its verified main commit; later documentation commits do not repoint it.
- **iel-v0.6.0-preview.1 — Research Workbench** (published prerelease 2026-12-16; tag identifies the verified main revision). [Release notes](releases/iel-v0.6.0-preview.1.md), [GitHub prerelease](https://github.com/IdentityOS/education-lab/releases/tag/iel-v0.6.0-preview.1). Source workbench revision `f6c4c099d1faf48bf8d6433bdf2a6b35445d5a59`. Registry, CLI, local interface, synthetic reproduction, pyBKT adapter, retrospective E-TRIALS and validation package. No independent human validation. Preserved and not repointed.
- **2026-12-16 pre-consolidation**: [archive branch](https://github.com/IdentityOS/education-lab/tree/archive/2026-12-16-pre-consolidation), commit `69afababb756b9f41a1b640e560031c95b615740`. Research website and integration infrastructure before merging the latest scientific stack.
- **IEL-010 integration**: `62798e24449d6b4e08c3fb612088fd553528d120` (PR #35 squash). Preserves the seven research files; [original artifact provenance](reviews/IEL-010-ARTIFACT-PROVENANCE.md).

- **IEL-011 integration**: `ed00170942b660b930ce83b1307e5074c4edd188` (PR #37 squash). Guard failure and validation package integrated; [scientific CI](https://github.com/IdentityOS/education-lab/actions/runs/49838065352) passed on the reconciled research head.

## Historical research snapshots (not integrated releases)

| Snapshot / purpose | Exact source commit | Review and limitations |
|---|---|---|
| v0.2 empirical stochastic learner | [991c9d2](https://github.com/IdentityOS/education-lab/tree/991c9d2c8b24a9196007ee2dc7b8f39a7d21dea4) | [#1](https://github.com/IdentityOS/education-lab/pull/1), held-out trajectory reference |
| v0.3 persistent trait/state | [727c98a](https://github.com/IdentityOS/education-lab/tree/727c98aca8b3f5c80d18178f1b9629773e60ff69) | [#2](https://github.com/IdentityOS/education-lab/pull/2), negative regression result |
| v0.3.1 difficulty/history calibration | [654806a](https://github.com/IdentityOS/education-lab/tree/654806a2f444e842a5148db8441f3836ef9d2512) | [#4](https://github.com/IdentityOS/education-lab/pull/4), school-shift diagnostic |
| v0.3.2 population validation | [44effe4](https://github.com/IdentityOS/education-lab/tree/44effe46149f3abe6ff2fe92581f6b4dcfd3ef1e) | [#5](https://github.com/IdentityOS/education-lab/pull/5), school-disjoint folds; mixed evidence |
| v0.4 modular cognition | [0da34f7](https://github.com/IdentityOS/education-lab/tree/0da34f796429083669ac30a3179631aebe7260c4) | [#6](https://github.com/IdentityOS/education-lab/pull/6), fitted behavioral model and isolated hypothetical mechanisms |
| TimeBack sandbox | [2703733](https://github.com/IdentityOS/education-lab/tree/2703733a20ad21d3646a0f0c4938b8e52441c455) | [#10](https://github.com/IdentityOS/education-lab/pull/10), one synthetic event, no production validation |
| Empirical event projection | [b23ee7a](https://github.com/IdentityOS/education-lab/tree/b23ee7ad397312d5344dcdd41d1bc3528115563d) | [#11](https://github.com/IdentityOS/education-lab/pull/11), offline fidelity audit |
| v0.5 native persistence and intervention harness | [358e1c2](https://github.com/IdentityOS/education-lab/tree/358e1c239cb59a5bc869c2d3ed4180b5882c5b62) | [#12](https://github.com/IdentityOS/education-lab/pull/12), no human intervention validation |
| v0.5 native scale | [621ecf3](https://github.com/IdentityOS/education-lab/tree/621ecf3b50811be4a569fd244d6514db93234d2b) | [#13](https://github.com/IdentityOS/education-lab/pull/13), 1,024-profile native equivalence |
| Apprentice Learner native | [a870ce5](https://github.com/IdentityOS/education-lab/tree/a870ce52c42fa986aa30dbf54d5e63f0f7d3f7b9) | [#16](https://github.com/IdentityOS/education-lab/pull/16), upstream fraction experiments and limited unaided performance |
| TutorGym native | [1f5d74f](https://github.com/IdentityOS/education-lab/tree/1f5d74fc6f67ad48c15f6999d0f18c7ac01f6396) | [#17](https://github.com/IdentityOS/education-lab/pull/17), pinned environment and continuation |
| IEL-001 retained-state ablation | [a293b39](https://github.com/IdentityOS/education-lab/tree/a293b390f26ff539f4924a7e6b1ac06eeb82f5d2) | [#18](https://github.com/IdentityOS/education-lab/pull/18), native dependencies needed |
| IEL-002/003 fidelity and paired interventions | [52084c4](https://github.com/IdentityOS/education-lab/tree/52084c4227a7627ca0b7671f778f8492e7c491d8) | [#20](https://github.com/IdentityOS/education-lab/pull/20), historical data restrictions and synthetic floor |
| IEL-004 individual dynamics | [a8ea612](https://github.com/IdentityOS/education-lab/tree/a8ea6121726add2aa9e905e90ecd5ab50c915341) | [#22](https://github.com/IdentityOS/education-lab/pull/22), underestimates learning gain |
| IEL-005 acquisition | [9bf40d4](https://github.com/IdentityOS/education-lab/tree/9bf40d41c7e9f36070d6d1dd5143776f5e0c0783) | [#24](https://github.com/IdentityOS/education-lab/pull/24), mixed BKT evidence |
| IEL-006 selection | [f9352a6](https://github.com/IdentityOS/education-lab/tree/f9352a6635ac093c213c22a56419cc4d33938811) | [#26](https://github.com/IdentityOS/education-lab/pull/26), stopping-rule bias |
| IEL-007 practice policy | [fad2f81](https://github.com/IdentityOS/education-lab/tree/fad2f81aa4f641e38b42a830e59c992ef93fb99b) | [#28](https://github.com/IdentityOS/education-lab/pull/28), observation-window limits |
| IEL-008 interruption | [11f8b23](https://github.com/IdentityOS/education-lab/tree/11f8b23486a04b4c9de1b21d6e34cb911f165296) | [#30](https://github.com/IdentityOS/education-lab/pull/30), censoring and rare-return limits |
| IEL-009 policy recovery | [adc3acf](https://github.com/IdentityOS/education-lab/tree/adc3acf012b36caa34956fdbab4861d6037398a9) | [#33](https://github.com/IdentityOS/education-lab/pull/33), synthetic recovery passes; transport fails |
| IEL-010 design discovery | [a00691d](https://github.com/IdentityOS/education-lab/tree/a00691def6ffef001d2927071d7c26d181eefd55) | [#35](https://github.com/IdentityOS/education-lab/pull/35), efficiency/mismatch fail |
| IEL-011 guarded design | [838d32f](https://github.com/IdentityOS/education-lab/tree/838d32fb11bc405fd3a153f43c823aa62e0d81f7) | [#37](https://github.com/IdentityOS/education-lab/pull/37), safety/efficiency fail, scoring package |
| Workbench v1 source | [f6c4c09](https://github.com/IdentityOS/education-lab/tree/f6c4c099d1faf48bf8d6433bdf2a6b35445d5a59) | [#38](https://github.com/IdentityOS/education-lab/pull/38), class-A benchmark and three reproductions |

## Recover without altering main

```sh
git fetch origin --tags
git worktree add --detach ../iel-old <full-commit-or-release-tag>
# Or create a new branch from a selected historical revision:
git switch -c research/revisit-<name> <full-commit-or-release-tag>
```

Read the version's own README/protocol, dependency and data-license requirements. To restore a previous version on main, submit a revert or a reviewed restoration PR; never reset or force-push main. Keep historic branches/tags and failed experiment records. See [release policy](RELEASE_POLICY.md).
