# IEL v0.6.0-preview.2: Consolidated research preview

Research preview, not classroom-ready software, a validated learner or a claim of human cognitive simulation. This preview consolidates the pending research stack integrated after `f10262500af62331f99934c3eeaac713774ef78b` and records negative findings, failed gates and provenance without promoting any readiness milestone.

## Source revisions and PRs

The release tag identifies the verified `main` commit. Original research branches and commit SHAs are preserved; integration occurred through reviewed reconciliation PRs using squash merge with the expected head SHA.

| Integrated work | Original PR(s) | Preserved source commit(s) | Integration PR / main commit |
|---|---|---|---|
| Aggregate benchmark audit and evaluation handoff | [#39](https://github.com/IdentityOS/education-lab/pull/39) | `9b0ee4b0dda590c7ba68b64426c506872b754d7a` | [#61](https://github.com/IdentityOS/education-lab/pull/61), `8f2f11388a141e25b22f539da4fd923dbd24d865` |
| IdentityOS snapshot binding and paired-study reproducibility | [#40](https://github.com/IdentityOS/education-lab/pull/40) | `e59d8a3571b27a0f4ab1332d50558c7e27998b6f` (with `572a5dd`) | [#62](https://github.com/IdentityOS/education-lab/pull/62), `a4a6304a5da9503d4ddc53ec6205dc79ba2ee1d9` |
| Extensible local-first research platform | [#41](https://github.com/IdentityOS/education-lab/pull/41) | `abb0b360de2b2bfa3ec929f7a3b22312819c1e7f` | [#63](https://github.com/IdentityOS/education-lab/pull/63), `9e3ca98fbffe0db2b81b8d2093174e8c0935764b` |
| Spacing diagnostic and SB01–SB07 | [#42](https://github.com/IdentityOS/education-lab/pull/42), [#43](https://github.com/IdentityOS/education-lab/pull/43), [#44](https://github.com/IdentityOS/education-lab/pull/44), [#46](https://github.com/IdentityOS/education-lab/pull/46), [#48](https://github.com/IdentityOS/education-lab/pull/48), [#50](https://github.com/IdentityOS/education-lab/pull/50), [#52](https://github.com/IdentityOS/education-lab/pull/52), [#54](https://github.com/IdentityOS/education-lab/pull/54) | `3da72f719f4a0d5dab50bbd88a6cc036b9fe7878`, `206cc29ffed41e9ca09f598060fc3e5abaec1574`, `b5b24748d25bd0da2530ed1037d5d56947f9f0b0`, `38b1bdb1de547481472162da90ef2ad0c6db6643`, `1121e33cbbf8194dd1225eb30f10d0fa9c707bce`, `2ca1cb70bb765a841948a5ce6243c6bf580e0678`, `4ecc460b7a520f1a18ece4366a077a9a72a25dfa`, `e2515cbd11f01ed8ad80102fd1ac9899a773f541` | [#64](https://github.com/IdentityOS/education-lab/pull/64), `dd796678556f6d9eb005dc23e2826f6580f6ccde` |
| RM01, KR01, KR02, KM01, HCT01 | [#56](https://github.com/IdentityOS/education-lab/pull/56), [#57](https://github.com/IdentityOS/education-lab/pull/57), [#58](https://github.com/IdentityOS/education-lab/pull/58), [#59](https://github.com/IdentityOS/education-lab/pull/59), [#60](https://github.com/IdentityOS/education-lab/pull/60) | `1fca7838fb6bffedff3684c576437c8e4a9fae38`, `bd231031926b23b1614a048b6211ffcc11f7f2b2`, `abfa2831e4727f82461083ecc42ac946de2b9c1a`, `2c9df83d2b079257b7665367d621118c867f46f0`, `e71c7ecc084be8ea4e623cb12edeabc08ede05bc` | [#65](https://github.com/IdentityOS/education-lab/pull/65), `59828a5eef83eeef49c419bf4ed065646549ea7b` |

The Alpha storage protocol/brief remains on `research/alpha-visit-frozen-demo` (`9a0cb41afd8972a8deaf4cfbcbc1029a67c77784`); it was not merged. Its synthetic storage parity evidence is cited in the public journal with explicit branch status.

## What changed

- Research platform: extensions, native population interface, frozen synthetic studies, durable jobs with cancellation/recovery, verified export, reproduction comparison and local browser workflow. Two integration fixes: join worker watcher threads before temporary-store cleanup; compare IEL-009 numeric outputs with an explicit `1e-6` absolute tolerance for cross-version float drift (observed max drift `1.61e-7` in fitted parameters, `5.07e-8` in scored contrasts, all gates identical; larger differences still fail).
- Public research record: spacing diagnostic SD01; SB01–SB07 studies; RM01 reconstructive-memory stress test; KR01/KR02 knowledge revision; KM01 calibration and selective prediction; HCT01 retrospective human category-transfer benchmark; and the journal-only Alpha storage parity entry. Every study reports its limits and failed gates.
- Evidence and provenance: local checks and existing CI artifacts reread; no raw or restricted participant records added to the repository or release. HCT01 uses public retrospective aggregate evidence (`stellalisy/decision_models_data`, revision `a4c846687020d787236eca69d4649e2de7edd881`) with no participant rows republished.

## Evidence classes and failed gates

- **Synthetic algorithm stress tests / engineering:** SD01, SB01, SB03–SB07 synthetic parts, RM01, KR01, KR02, KM01, Alpha storage parity. These are not human validation or cognitive simulation.
- **Retrospective public human data (class A):** SB02, SB04–SB07 public-data analyses, HCT01. Retrospective and not independently held prospective evaluation.
- **Failed scientific gates (preserved, not tuned away):** SD01 both exploratory checks; RM01 G3 safety under change (stable transfer accuracy 1877/5000 and changed wrong 4556/15000); KR01 at two probes (unmodeled wrong 8.975%, noisy wrong 25.6875%, despite six-probe gates passing); KR02 all three scientific gates (`wrongAll`, `coverageAll`, `accuracyAll` false; native version replay 512/512 checks passed); KM01 risk-coverage and Brier gates failed, ECE passed; HCT01 primary gate failed in both held-out cohorts. IEL-010 efficiency/mismatch and IEL-011 safety/efficiency remain failed.
- **Engineering parity only:** native IdentityOS vs ordinary JSON recovery passed without a predictive-advantage or crash-durability claim. KR02 512 recovery checks; KM01 64 fitted states and 704 exact predictions; HCT01 synthetic snapshot 8 exact predictions; Alpha 12,000 recovery checks (3 seeds × 2 versions × 2 backends × 1,000 profiles), zero mismatches.
- **No milestone promotion.** Readiness remains 5/8 administrative, 3/8 strict, 1/8 fully achieved. No human intervention validation, independent outcome custody, external researcher reproduction, classroom effectiveness or partnership is established.

## Reproduction

Local quick checks with Python 3.12 and the pinned IdentityOS SDK checkout `9e12b149b76a5c1ee57c694e3d5571194f2c56a6` as a sibling directory:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r workbench/requirements-optional.txt
python -m unittest discover -s tests -v
python -m unittest discover -s validation_package -v
python -m workbench registry
python -m workbench reproduce --experiment IEL-009 --out /tmp/iel009
python -m workbench reproduce --experiment IEL-010 --out /tmp/iel010
python -m workbench reproduce --experiment IEL-011 --out /tmp/iel011
```

Set `PYTHONPATH=/path/to/pinned/IdentityOS:.` when running native tests. The consolidated platform supports `lab` workflows and the documented study commands in `research/*/README.md`, `research/*/PROTOCOL.md`, `research/sb06/EXTENSION.md` and `docs/workbench/`. Node-based synthetic studies (RM01/KR01/KR02/KM01) are reproducible with Node 22 and the commands in their protocol/workflow files; HCT01 requires downloading the pinned public source files under their own terms. Do not add raw or restricted data to Git or release assets.

## Data rights and custody

Original IEL software is Apache-2.0; eligible documentation is CC BY 4.0. Third-party datasets and restricted derivatives are excluded from those licenses. E-TRIALS, Duolingo-derived public traces, Open University/Confidence Database and category-learning archives remain subject to their source terms. No student records or participant-level rows are included in this release. No private or identifiable data were accessed for this consolidation.

## Known blockers

- No external independent reviewer, custodian or independent outcome-free human evaluation has been secured; HCT01 blind handoff is proposed, not sent or executed.
- Raw-source audit and provenance checks for the E-TRIALS retrospective benchmark remain blocked.
- Alpha visit rehearsal and discussion have not occurred; visit is logistics only (2027-03-04).
- No agreed academic or Rwanda collaboration, manuscript, pilot plan or external funding.
- Synthetic keys (e.g., RM01/KR01/KR02/KM01 seed IDs) are reused across regimes and are not independent human populations; gates are model-relative.

## Recovery

Older versions remain recoverable without altering `main`:

```sh
git fetch origin --tags
git worktree add --detach ../iel-preview-1 iel-v0.6.0-preview.1
# or inspect any full source commit listed above
git worktree add --detach ../iel-source <full-commit>
```

The previous prerelease `iel-v0.6.0-preview.1` is preserved and was not repointed. For older learner versions and snapshots see the [version catalog](../VERSIONS.md). Never force-push or rewrite `main`; submit a reviewed revert or restoration PR instead.
