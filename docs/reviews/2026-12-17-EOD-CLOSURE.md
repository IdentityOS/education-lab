# Education Lab EOD research consolidation closure (2026-12-17)

Status: **closure and publication record, not a new experiment or validation cycle.**

Scope: integrate all compatible pending research PRs, reconcile the public
journal and decision ledger with every material finding, publish a new SemVer
research-preview release, verify exact-head CI and GitHub Pages, preserve
historical refs, and record blockers honestly.

Dates: consolidation work was committed and published on 2026-12-18 UTC
(2026-12-17 local); the report filename follows the local EOD date.

## 1. Main revision and PR reconciliation

- Starting `main`: `f10262500af62331f99934c3eeaac713774ef78b`.
- Consolidated release main: `2a9a5b493a2ebfaae58930197b2fb67e3e0447d5`
  (tag `iel-v0.6.0-preview.2`).
- This closure record is merged after the release by a reviewed documentation
  PR; `git log origin/main` records the final closure merge SHA.

| Work | Source PR(s) and preserved heads | Integration route | Main commit | Outcome |
|---|---|---|---|---|
| Aggregate benchmark audit and independent-evaluation readiness | [#39](https://github.com/IdentityOS/education-lab/pull/39) (`9b0ee4b0dda590c7ba68b64426c506872b754d7a`) | [PR #61](https://github.com/IdentityOS/education-lab/pull/61), head `ca0f1fa3096327e1c723a01f616c94923e431708` | `8f2f11388a141e25b22f539da4fd923dbd24d865` | Integrated; #39 closed superseded |
| IdentityOS snapshot binding and paired-study reproducibility | [#40](https://github.com/IdentityOS/education-lab/pull/40) (`e59d8a3571b27a0f4ab1332d50558c7e27998b6f`) | [PR #62](https://github.com/IdentityOS/education-lab/pull/62), head `76193fa696cfc4d8625f15a48638244d4e2d4ad1` | `a4a6304a5da9503d4ddc53ec6205dc79ba2ee1d9` | Integrated; #40 closed superseded |
| Extensible local-first research platform | [#41](https://github.com/IdentityOS/education-lab/pull/41) (`abb0b360de2b2bfa3ec929f7a3b22312819c1e7f`) | [PR #63](https://github.com/IdentityOS/education-lab/pull/63), head `039f59191721836acc9a43f99dbff31fccfa1a8d` | `9e3ca98fbffe0db2b81b8d2093174e8c0935764b` | Integrated with two reconciliation fixes; #41 closed superseded |
| SD01 and SB01–SB07 research stack | [#42](https://github.com/IdentityOS/education-lab/pull/42), [#43](https://github.com/IdentityOS/education-lab/pull/43), [#44](https://github.com/IdentityOS/education-lab/pull/44), [#46](https://github.com/IdentityOS/education-lab/pull/46), [#48](https://github.com/IdentityOS/education-lab/pull/48), [#50](https://github.com/IdentityOS/education-lab/pull/50), [#52](https://github.com/IdentityOS/education-lab/pull/52), [#54](https://github.com/IdentityOS/education-lab/pull/54); heads `3da72f71…`, `206cc29f…`, `b5b24748…`, `38b1bdb1…`, `1121e33c…`, `2ca1cb70…`, `4ecc460b…`, `e2515cbd…` | [PR #64](https://github.com/IdentityOS/education-lab/pull/64), head `fcd6b7632fa0984a15508127576a528c837b4870` (22 commits preserved on integration branch) | `dd796678556f6d9eb005dc23e2826f6580f6ccde` | Integrated; all eight source PRs closed superseded |
| RM01, KR01, KR02, KM01, HCT01 research stack | [#56](https://github.com/IdentityOS/education-lab/pull/56), [#57](https://github.com/IdentityOS/education-lab/pull/57), [#58](https://github.com/IdentityOS/education-lab/pull/58), [#59](https://github.com/IdentityOS/education-lab/pull/59), [#60](https://github.com/IdentityOS/education-lab/pull/60); heads `1fca7838…`, `bd231031…`, `abfa2831…`, `2c9df83d…`, `e71c7ecc…` | [PR #65](https://github.com/IdentityOS/education-lab/pull/65), head `4e500144d438752bdf8fe20c068b52d476c734f7` (10 commits preserved on integration branch) | `59828a5eef83eeef49c419bf4ed065646549ea7b` | Integrated; all five source PRs closed superseded |
| Journal, ledger, readiness and preview.2 reconciliation | — | [PR #66](https://github.com/IdentityOS/education-lab/pull/66), head `4c989533063c54b7da952eab19eac34d1f920938` | `a5507e4fec5873d2ed9dc971e96bfd332c4e645a` | Integrated |
| Research-release workflow pinned-SDK fix | — | [PR #67](https://github.com/IdentityOS/education-lab/pull/67), head `9cf03a8e248fe726bc89d0d1efc820deb920be49` | `2a9a5b493a2ebfaae58930197b2fb67e3e0447d5` | Integrated; release verification then passed |

Historical open snapshot PRs [1](https://github.com/IdentityOS/education-lab/pull/1),
[2](https://github.com/IdentityOS/education-lab/pull/2),
[4](https://github.com/IdentityOS/education-lab/pull/4),
[5](https://github.com/IdentityOS/education-lab/pull/5),
[6](https://github.com/IdentityOS/education-lab/pull/6),
[10](https://github.com/IdentityOS/education-lab/pull/10),
[11](https://github.com/IdentityOS/education-lab/pull/11),
[12](https://github.com/IdentityOS/education-lab/pull/12),
[13](https://github.com/IdentityOS/education-lab/pull/13),
[16](https://github.com/IdentityOS/education-lab/pull/16),
[17](https://github.com/IdentityOS/education-lab/pull/17),
[18](https://github.com/IdentityOS/education-lab/pull/18),
[20](https://github.com/IdentityOS/education-lab/pull/20),
[22](https://github.com/IdentityOS/education-lab/pull/22),
[24](https://github.com/IdentityOS/education-lab/pull/24),
[26](https://github.com/IdentityOS/education-lab/pull/26),
[28](https://github.com/IdentityOS/education-lab/pull/28),
[30](https://github.com/IdentityOS/education-lab/pull/30) and
[33](https://github.com/IdentityOS/education-lab/pull/33) were closed with
factual comments as retained historical snapshots, not integrated as new
research claims. Their categories are: v0.2/v0.3 snapshots (#1, #2, #4, #5, #6),
synthetic/handoff engineering snapshots (#10, #11, #12, #13, #16, #17, #18),
restricted-data or earlier IEL snapshots (#20, #22, #24, #26, #28, #30), and
the IEL-009 source snapshot (#33). Their exact commits remain preserved on
their original branches and catalogued in [`../VERSIONS.md`](../VERSIONS.md).
No historical ref, tag or branch was deleted or force-pushed.

Blocked / not integrated: the Alpha branch
`research/alpha-visit-frozen-demo` (`9a0cb41afd8972a8deaf4cfbcbc1029a67c77784`)
has six additive commits and no PR. Its synthetic storage parity evidence is
recorded in the journal with explicit unmerged-branch status. Alpha rehearsal
and discussion were not performed. Restricted-data IEL-002 and IEL-004–008
work remains blocked by source access and terms.

## 2. Dependency graph and conflict resolutions

All source branches were based on `ceaccc6` (pre-existing main, before the
starting `f102625`). `f102625` already included the public journal PR #55. The
stack structure was:

```text
f102625 starting main
 └─ #39 (1 commit) ──► integration #61 ──► main 8f2f113
     └─ #40 (+2 commits) ──► integration #62 ──► main a4a6304
         └─ #41 (+4 commits) ──► integration #63 ──► main 9e3ca98
             ├─ #42 SD01 ─ #43 SB01 ─ #44 SB02 ─ #46 SB03
             │  ─ #48 SB04 ─ #50 SB05 ─ #52 SB06 ─ #54 SB07
             │  (+22 commits) ──► integration #64 ──► main dd79667
             ├─ #56 RM01 ─ #57 KR01 ─ #58 KR02 ─ #59 KM01 ─ #60 HCT01
             │  (+10 commits) ──► integration #65 ──► main 59828a5
             └─ alpha-visit-frozen-demo (+6 commits to 9a0cb41), unmerged
```

Each source stack was integrated onto the then-current `main` by a reviewed
reconciliation PR; source pointers were never rewritten and `main` was never
force-pushed. Because branch protection requires linear history, `main`
records one squash commit per reconciliation PR while the integration branches
preserve the original commit sequence and commit messages.

Conflict/repair resolutions:

- **#63 watcher cleanup:** a flaky temporary-store cleanup test was fixed by
  joining worker watcher threads via `LabManager.shutdown()` in commit
  `184f49e`.
- **#63 IEL-009 numeric comparison:** cross-version numeric drift broke exact
  JSON equality (observed maximum `1.61e-7` in fitted parameters and `5.07e-8`
  in scored contrasts moving from numpy 2.3.5/scipy 1.17.0 to
  numpy 2.5.5/scipy 1.18.1). Commit `039f591` added
  `scientific_close_enough` with absolute tolerance `1e-6`, plus regression
  tests and documentation; larger differences still fail and all gates were
  unchanged.
- **#64 / #65:** the stacked suffixes were re-based/cherry-picked onto the
  latest main after #61–#63; no additional code conflict required a semantic
  change. The original source commits and branches remain recoverable.
- **Release workflow failure and recovery:** the push-triggered preview.2
  release run [50229284313](https://github.com/IdentityOS/education-lab/actions/runs/50229284313)
  failed in `verify` because the release workflow ran all root tests without
  checking out the pinned native IdentityOS SDK (`MissingNativeSDK`). No tag
  or release was created by the failure. [PR #67](https://github.com/IdentityOS/education-lab/pull/67)
  added the same pinned SDK checkout, revision assertion and `PYTHONPATH` used
  by Python CI; after merge, a manual `workflow_dispatch` run
  [50229694274](https://github.com/IdentityOS/education-lab/actions/runs/50229694274)
  passed `verify` and `publish` and created the prerelease.

## 3. Exact-head CI and local tests

Every reconciliation PR was checked at its exact head before squash merge with
`--match-head-commit`:

| PR | Exact head | Reported checks |
|---|---|---|
| #61 | `ca0f1fa3096327e1c723a01f616c94923e431708` | `test` pass (2 workflow events), `workbench tests and reproductions` pass |
| #62 | `76193fa696cfc4d8625f15a48638244d4e2d4ad1` | `test` pass, `workbench tests and reproductions` pass, `custody` pass, `synthetic-benchmark` pass |
| #63 | `039f59191721836acc9a43f99dbff31fccfa1a8d` | `test` pass, `workbench tests and reproductions` pass, `custody` pass |
| #64 | `fcd6b7632fa0984a15508127576a528c837b4870` | `test` pass (2 workflow events) |
| #65 | `4e500144d438752bdf8fe20c068b52d476c734f7` | `test` pass (2 workflow events) |
| #66 | `4c989533063c54b7da952eab19eac34d1f920938` | `test` pass (runs 50228973045, 50228966170) |
| #67 | `9cf03a8e248fe726bc89d0d1efc820deb920be49` | `test` pass (run 50229548571) |

Release main `2a9a5b4` exact-head runs:

- Python CI [50229682626](https://github.com/IdentityOS/education-lab/actions/runs/50229682626): success.
- Research preview release [50229694274](https://github.com/IdentityOS/education-lab/actions/runs/50229694274): success; `verify` and `publish` passed.
- Pages build/deployment [50229681011](https://github.com/IdentityOS/education-lab/actions/runs/50229681011): success.
- The earlier release run on `a5507e4` failed as described above and published nothing.

Local checks performed with Python 3.12.3, numpy 2.5.5, scipy 1.18.1,
`PYTHONPATH=/tmp/opencode/native-sdk:.`, pinned SDK
`9e12b149b76a5c1ee57c694e3d5571194f2c56a6`:

- At head `4c98953` (Python code unchanged by the later workflow-only #67):
  `python -m unittest discover -s tests` — **56 tests passed, 1 skipped**
  (browser-dependent test; no browser installed).
- `python -m unittest discover -s validation_package` — **15 tests passed**.
- Nested suites on the same tree: `integrations/timeback/tests` 11 passed,
  `research/iel009` 4 passed, `research/iel010` 5 passed, `research/iel011`
  15 passed, `research/sb03` 4 passed (**39 nested tests passed**).
- Artifact/data checks: downloaded zips re-hashed against recorded SHA-256
  values; RM01/KR01/KR02/KM01/HCT01 gate JSON and counters reread; KM01 64
  restored states equal and 704 predictions replayed; KR02 native read 512
  checks; Alpha storage 24 rows and zero mismatches.

## 4. Preview versions and recovery

| Version | Tag target | Release status |
|---|---|---|
| `iel-v0.6.0-preview.1` | `ceaccc69c60b16430aa1782a6a273a61a72914e7` | Published prerelease 2026-12-16T16:00:29Z, asset `iel010-synthetic-results.zip` (32,621 bytes); preserved and not repointed |
| `iel-v0.6.0-preview.2` | `2a9a5b493a2ebfaae58930197b2fb67e3e0447d5` | Published prerelease 2026-12-18T05:09:01Z, notes from [`../releases/iel-v0.6.0-preview.2.md`](../releases/iel-v0.6.0-preview.2.md); no binary assets |

Recovery commands without altering `main`:

```sh
git fetch origin --tags
git worktree add --detach ../iel-preview-1 iel-v0.6.0-preview.1
git worktree add --detach ../iel-preview-2 iel-v0.6.0-preview.2
git worktree add --detach ../iel-source <full-source-commit>
```

Reproduction for the consolidated workbench, using a pinned SDK sibling
checkout at `9e12b149b76a5c1ee57c694e3d5571194f2c56a6`:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r workbench/requirements-optional.txt
PYTHONPATH=/path/to/native-sdk:. python -m unittest discover -s tests -v
PYTHONPATH=/path/to/native-sdk:. python -m unittest discover -s validation_package -v
python -m workbench registry
python -m workbench reproduce --experiment IEL-009 --out /tmp/iel009
python -m workbench reproduce --experiment IEL-010 --out /tmp/iel010
python -m workbench reproduce --experiment IEL-011 --out /tmp/iel011
python -m workbench learner-demo --learner pybkt
```

Synthetic study commands and protocols are in `research/*/PROTOCOL.md`,
`research/*/README.md` and `docs/workbench/`; Node-based studies use Node 22.
HCT01 requires downloading the pinned public source files under their own
terms. Do not commit raw or restricted data.

## 5. Public journal reconciliation matrix

Live page: <https://identityos.github.io/education-lab/>. Existing journal
entries were retained; this consolidation added the RM01/KR01/KR02/KM01/HCT01/
Alpha/preview.2 cards and updated the curated date to 2026-12-17. Every card
states limits and gates explicitly:

| Item | Journal / ledger state | Evidence class | Outcome and caveat |
|---|---|---|---|
| SD01 | Existing card and ledger; retained | Synthetic diagnostic | Spacing advantage fell from +5.41 to −0.03 pp when final practice time matched; separate ten-item design caps expected default-model advantage at 12.16 pp; not human validation |
| SB01 | Existing cards; retained | Synthetic + archive audit | 55/100 cases run, controls passed, learner missed published spacing pattern; 45 questions unsupported; equal-budget test inconclusive |
| SB02 | Existing cards; retained | Retrospective public human data | Correct history matching reduced recall error by 0.85% and 1.25% on two groups; no unique storage advantage; practice model underestimated recall |
| SB03 | Existing cards; retained | Retrospective public human data + synthetic actions | FSRS improved learner-weighted MSE over IEL but trailed simple fitted baseline; 45 action comparisons separate; approximate ratings |
| SB04 | Existing card; retained | Retrospective public human data | Five predictors on 28,348 later submissions, 5,950 held-out learners; history helped overall (4.80% vs module rate, 1.03% vs counts) but winner changed by course |
| SB05 | Existing card; retained | Retrospective public + synthetic | Larger model lost (Brier .2764 vs .2219; timing regression .0157); only four scores below 40; rollback tied; model sensitive to answer order |
| SB06 | Existing card; retained | Retrospective public human data | 880,279 held-out responses from 3,427 records across 14 datasets; personal profiles won 5/14; frozen blend result reported with limits; no identity-uniqueness claim |
| SB07 | Existing card; retained | Retrospective public + engineering preview | Selector retained baseline in 4 datasets, improved clearly in 1, inconclusive in 1 across 383,952 held-out responses; defaults unchanged; OU submission analysis reported separately |
| RM01 | Added card, ledger entry `RM01` | Synthetic algorithm stress test | G1/G2 passed stable; G3 failed (4,556/15,000 wrong under change; 1,877/5,000 stable transfer correct; all answered changed novel wrong); synthetic only |
| KR01 | Added card, ledger entry `KR01` | Synthetic algorithm stress test | Six-probe gates passed, but two-probe wrong rates 8.975% unmodeled / 25.6875% noisy; six-probe noisy accuracy 2.56% (59/264 wrong); candidate library includes true forms; conditional feasibility only |
| KR02 | Added card, ledger entry `KR02` | Synthetic algorithm stress test + native replay | All three scientific gates failed; 24-observation wrong counts 786/11,000 step and 898/11,000 noisy shift; 0 coverage accuracy on unseen wave; kernel baseline 96.85%/81.79%; 512/512 native recovery checks passed, no superiority/durability claim |
| KM01 | Added card, ledger entry `KM01` | Synthetic calibration + native replay | ECE passed (.0095), Brier and subgroup risk/coverage gates failed; noisy-stable error 18.02% vs 11.81% underlying; logistic met subgroup criteria only in offset/slope; 64 fitted states restored, 704 predictions exact |
| HCT01 | Added card, ledger entry `HCT01` | Retrospective public human data, class A | 101 fit, 25 same-study + 20 cross-structure held-out participants (45 total); 90 novel responses; primary gate failed both cohorts (adaptive .7192 vs choice-frequency .6742 same-study; .6791 vs .6741 cross-structure); prior-choice information confound; no participant rows republished; no independent custody |
| Alpha storage parity | Added journal-only card, ledger entry `Alpha storage parity` | Synthetic engineering parity, unmerged branch | 3 seeds × 2 versions × 2 backends, 1,000 profiles, 12,000 recovery checks, zero mismatches; initial store 393,375 vs 79,485 bytes (~4.95×) and slower native read/write; no crash-durability, predictive-advantage, human-efficacy or partnership claim; branch `9a0cb41` unmerged, brief/rehearsal incomplete |
| Platform/preview.2 | Added card | Engineering infrastructure | Extensible local-first workbench, durable jobs, cancellation/recovery, verified export, reproduction comparison; preview.2 release notes/provenance; no milestone promotion |

Decision ledger: [`../RESEARCH_DECISION_LEDGER.md`](../RESEARCH_DECISION_LEDGER.md)
appended entries for RM01, KR01, KR02, KM01, HCT01, Alpha storage parity and
EOD consolidation. Readiness log:
[`../READINESS-TRACKER.md`](../READINESS-TRACKER.md) records this consolidation
with **no score change: 5/8 administrative/official, 3/8 strict, 1/8 fully
achieved**. No milestone acceptance criterion was demonstrably newly met.

## 6. Live Pages verification

- GitHub Pages API reports `status: built`, source branch `main`, path
  `/docs`, URL <https://identityos.github.io/education-lab/>.
- Pages deployment run [50229681011](https://github.com/IdentityOS/education-lab/actions/runs/50229681011)
  succeeded for `2a9a5b493a2ebfaae58930197b2fb67e3e0447d5`; latest build
  commit matches the release main.
- Live fetch of <https://identityos.github.io/education-lab/> returned
  HTTP/2 200, 45 `<article>` elements, and contained the HCT01, KM01, KR02,
  KR01, RM01, alpha-storage and preview-2 cards plus the pinned evidence text
  (`90 novel responses`, `12,000 recovery checks`, `iel-v0.6.0-preview.2`).
  The release notes link in the preview card points to
  `https://github.com/IdentityOS/education-lab/blob/main/docs/releases/iel-v0.6.0-preview.2.md`.

## 7. Artifact and provenance audit

| Work | Workflow run / artifact | SHA-256 verified | Audit notes |
|---|---|---|---|
| RM01 | run [49984065560](https://github.com/IdentityOS/education-lab/actions/runs/49984065560), artifact `17083193772` | `f579f0ac5ffe30a0db353e1936523bfbfade4090d5007f30f4ea9e6105499cff` | synthetic only; negative safety gates preserved |
| KR01 | run [49985733631](https://github.com/IdentityOS/education-lab/actions/runs/49985733631), artifact `17085330303` | `c63e11970d9958dcc006e56f65a4316eb1723e4fb2b5b3ff4e60e1840cc853da` | six-probe gates true, two-probe unsafe/noisy caveat recorded |
| KR02 science | run [49988660034](https://github.com/IdentityOS/education-lab/actions/runs/49988660034), artifact `17086340951` | `d04b1ec922efa693ab3b70ee8437488633eeaefda7a5c0dd6bce9118ef9cda54` | all three scientific gates false |
| KR02 native | artifact `17085108757` | `a0f165b76bd5f615dde600c9644caad9a28cecf9d523b81f7f7363124f74d36e` | write checks 0, read checks 512; engineering parity only |
| KM01 | run [49989743772](https://github.com/IdentityOS/education-lab/actions/runs/49989743772), artifact `17085688929` | `d5138a46c3ec8899c5436b1bd4184a71214f15566509054072d01afccc80f860` | gates riskCoverage false, brier false, ece true; 64 states, 704 exact replay predictions |
| HCT01 | run [49992785623](https://github.com/IdentityOS/education-lab/actions/runs/49992785623), artifact `17087143232` | `adfee89d1ff3b15df5c0433cc3dc68426dfd269e900a258dec02b525b8db064c` | public retrospective data `stellalisy/decision_models_data` revision `a4c846687020d787236eca69d4649e2de7edd881`; no participant rows republished; primary gate false both cohorts; blind handoff has no independent partner/outcomes |
| Alpha storage | runs [49916814605](https://github.com/IdentityOS/education-lab/actions/runs/49916814605), [49920002313](https://github.com/IdentityOS/education-lab/actions/runs/49920002313), artifact `17054678500` | downloaded zip `a858bd55e709417d759fa32942a16aebb6a74c1e12f762ca75dd1198a7d60751` | 24 rows, zero mismatches, 1,000 profiles; branch pinned `9a0cb41afd8972a8deaf4cfbcbc1029a67c77784`; not merged |

Provenance checks: starting/end refs and tags preserved; preview.1 release asset
remains present; preview.2 tag targets `2a9a5b4`; source commits and original
branch refs remain present (68 remote heads at audit); no restricted data, raw
participant rows, secrets or large generated artifacts were committed. All
journal/report links to pinned commits were checked against `git cat-file`.

## 8. Outstanding blockers and limits

- No external independent reviewer, custodian or outcome-free human evaluation
  has been secured; HCT01 blind handoff is proposed, not sent or executed.
- Raw-source E-TRIALS audit remains blocked (source uniqueness, assignment,
  missingness, outcome orientation and normalization checks need source
  access); E-TRIALS retrospective benchmark claims remain unverified at
  source level.
- Restricted-data experiments IEL-002 and IEL-004–008 remain blocked; no
  restricted data were accessed or published for this consolidation.
- Alpha frozen mission is proposed and not independently approved; the
  15-minute rehearsal and discussion did not occur; the visit (2027-03-04) is
  logistics only. Alpha branch remains unmerged with no PR.
- No agreed academic or Rwanda collaboration, manuscript, pilot plan, external
  researcher reproduction or external funding.
- Scientific failures remain: SD01 exploratory checks, RM01 G3, KR01
  two-probe safety, KR02 all scientific gates, KM01 risk/Brier gates, HCT01
  primary gate both cohorts, and earlier IEL-010/011 failed gates.
- Synthetic seed IDs are reused across regimes and are not independent human
  populations; gates are model-relative; no human cognitive simulation,
  educational efficacy or IdentityOS-unique superiority claim is supported.
- Readiness scores and annual targets are unchanged: official 5/8, strict 3/8,
  1/8 fully achieved.

## 9. Release workflow recovery reference

If a future release workflow needs re-verification after a fix, the workflow is
`.github/workflows/research-release.yml` with `workflow_dispatch`, and the
publish job refuses to overwrite an existing tag/release for a different SHA.
The preview.2 incident and fix are recorded in §2; no historical release was
repointed.
