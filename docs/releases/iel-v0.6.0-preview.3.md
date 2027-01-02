# IEL v0.6.0-preview.3 — Provenance and publication-audit documentation follow-up

**Status: proposed, not released.** This is a research-preview version, separate from learner versions v0.2–v0.5 and experiment IDs IEL-001–011. Do not treat this document or PR as a published release.

## Source and change

- Source main before integration: `582e3695815024f48ea562c759080bab28ff5ad1`.
- PR #69: https://github.com/IdentityOS/education-lab/pull/69
- PR #69 squash commit: `a2cd0f74b61013c1562318d3ef6f91772db4d8e1`.
- Changed files: `README.md`, `docs/index.html`, `docs/reviews/2026-12-18-EVIDENCE-RETENTION.md`.
- Capability: public provenance audit and pinned historical journal evidence links. No experiment code, model, dataset or scientific result changed.

## Evidence and limitations

The audit documents 49 original GitHub Actions ZIP archives as individually SHA-256 and ZIP-integrity verified, plus two private backup copies outside Actions retention. Current GitHub Actions artifact listing returned 49 unexpired artifacts, with expirations spanning 2027-03-09 through 2027-03-18. Those artifacts are temporary Actions artifacts, not permanent archival guarantees. The two private copies were not accessed or independently rehashed in this run.

No raw participant records, private backup URLs or restricted data were added. Public redistribution and release-asset publication remain withheld pending source-specific rights review. This documentation does not establish live Pages deployment freshness, external-link resolution, independent human validation, scientific promotion or a readiness-score change.

## CI and verification

- PR #69 exact-head Python CI: https://github.com/IdentityOS/education-lab/actions/runs/50452118846 (completed successfully).
- Main CI before integration: https://github.com/IdentityOS/education-lab/actions/runs/52774175676 (completed successfully).
- PR #69 was squash-merged using expected head SHA `6f0e33a7bed10f5a833d9d7d50bf11636a8bd8a3`; resulting commit `a2cd0f74b61013c1562318d3ef6f91772db4d8e1`.
- A post-merge workflow run was not returned for that merge commit at the time of this draft. The combined commit-status endpoint returned no statuses. Do not claim post-merge CI passed until a new run is observed.
- GitHub Pages rendered content could not be retrieved in this run. Deployment freshness and all live/external links remain unverified.

## Reproducibility and dependencies

This is a documentation-only change; no experiment execution is required or implied. Inspect the exact integrated diff and source revision:

```sh
git fetch origin --tags
git show --stat --oneline a2cd0f74b61013c1562318d3ef6f91772db4d8e1
git show --format=fuller --find-renames a2cd0f74b61013c1562318d3ef6f91772db4d8e1
```

The historical archive audit's original verification method and artifact identifiers are recorded in `docs/reviews/2026-12-18-EVIDENCE-RETENTION.md`. Archive bytes and private backups are not part of this release. No new software dependencies.

## Recovery

The source change is recoverable at the full commit SHA above:

```sh
git fetch origin
git worktree add --detach ../iel-provenance-audit a2cd0f74b61013c1562318d3ef6f91772db4d8e1
```

The proposed preview tag must never be moved once published. Older preview tags and historical learner revisions remain untouched. To undo a later integration, use a reviewed revert PR, never rewrite main.
