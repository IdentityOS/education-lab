# Native v0.5 equivalence

Status: **PASS**. Generated from
`results_v05_native.json` (SHA-256 `5e1f39c841577782a9b4d78070f6843c1f35f3151b2a0c474d8f2674bcdc673f`). Do not edit by hand; rerun
`build_native_report.py`.

## Claim

The unchanged reference learner produces the same generated behavior whether it
runs on plain in-memory objects or on real IdentityOS identities persisted
through the pinned SDK and resumed in a fresh Python interpreter.

This is an integration-equivalence claim. It is **not** a human learning-effect
claim, a causal claim, or evidence that the simulator is valid for children.

## SDK and isolation

- Package: `identityos` version `2.1.0`.
- Source pin: `91ae328e69b3edf14491ac85c8e3b27ed5fd661f`.
- Backend: `runtime.persistence.JSONFileBackend`.
- Namespace: `iel:learner:v1`.
- Dedicated empty research store with a marker file; never the production
  identity store.
- Synthetic identity IDs only (`iel-` + 32 hex characters).
- No LLM calls, no production runtime calls, no paid inference, no network calls
  during the run.

## Method

For each matched profile the harness:

1. builds the exact profile order used by `intervention_v05.trial` (for the full
   run, all 1,024 profiles in their documented order; smaller tiers use evenly
   spaced profiles so every tier spans all eight skills);
2. runs the reference arm loop on in-memory `Learner` objects;
3. creates one base identity per profile and forks it once per arm
   (stopping rules 2, 3, 4), so every arm starts from the identical checkpoint;
4. starts a **fresh Python interpreter** that loads the store, restores each
   fork, advances it, and commits it;
5. compares the native result to the standalone result.

The traced arm loop is asserted against the original `run_arm` metrics, so the
harness cannot silently change simulation semantics.

## Exact-equality definition

- Event level: SHA-256 of the canonical event trace (skill, item, correctness,
  milliseconds, hints, attempts, and practice/assessment marker) must match.
- Checkpoint level: the final serialized `Learner` checkpoint, including PRNG
  state and per-skill history, must be byte-identical JSON.
- Aggregate level: the metric list `[questions, threshold reached, seconds,
  assessment accuracy]` must be exactly equal.

Across all tiers this is 3,462 arm traces over 4,616
identities with zero mismatches.

## Results

| Profiles | Identities | Arm traces | Status | Fit ms | Setup ms | Child ms | Create ms (med) | Fork ms (med) | Restore ms (med) | Commit ms (med) | Peak RSS MiB | Store MiB |
|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 120 | 90 | PASS | 7633 | 18990 | 18461 | 84.5 | 174.4 | 89.1 | 2.77 | 293.27 | 1.31 |
| 100 | 400 | 300 | PASS | 7473 | 47471 | 43031 | 49.7 | 114.0 | 115.4 | 2.80 | 291.23 | 4.36 |
| 1024 | 4096 | 3072 | PASS | 8285 | 1316437 | 1558249 | 115.4 | 372.4 | 469.8 | 10.22 | 360.33 | 44.69 |

Timings are from this single machine and are illustrative, not a benchmark
contract. Store size grows with the number of identities, not with raw data.

## Checks

Per tier:

- `comparison.exact`: no event, checkpoint, or metric mismatch.
- `lineage.parent_identity_ok`: every fork names its base as parent and records
  the base checkpoint digest.
- `lineage.base_checkpoint_unchanged`: committing arms never mutates the base.
- `lineage.branches_persisted`: a later read returns the committed checkpoint.
- `compatibility`: model-fingerprint mismatch, integrity tampering, wrong model,
  wrong schema, and invalid learner transitions are all rejected. The early
  harness mislabeled the transition check as stale-CAS; the evidence summarizer
  corrects that label. Native stale-CAS is not established by that check.

## Reproduction

```sh
export CSV=/path/to/skill_builder_data.csv
export PYTHON=.venv/bin/python
./run_native_scale.sh 30 100 1024
python summarize_native.py \
  /tmp/opencode/iel-native-runs/p30-result.json \
  /tmp/opencode/iel-native-runs/p100-result.json \
  /tmp/opencode/iel-native-runs/p1024-result.json \
  --out results_v05_native.json
python build_native_report.py results_v05_native.json --out NATIVE_EQUIVALENCE.md
```

The standalone aggregate reproduction is checked with:

```sh
python intervention_v05.py "$CSV" --out /tmp/reproduced_v05.json
python compare_results.py results_v05.json /tmp/reproduced_v05.json
```

## Limitations

- Single writer. Crash atomicity is only what `JSONFileBackend` provides; there is
  no multiwriter transaction support.
- The fresh interpreter proves persistence across process restart, not crash
  recovery at arbitrary byte offsets.
- Forks are isolated at the checkpoint/namespace level, not as separate OS
  sandboxes.
- The harness does not model LLM behavior, tools, timelines, or the deployed
  runtime.
- Exact equality shows the adapter is behavior-preserving; it says nothing about
  whether the simulation is educationally valid.
- Raw data, student identifiers, fitted donor pools, checkpoints, and identity
  store files are never written to Git.
