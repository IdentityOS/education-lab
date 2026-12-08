# v0.5 findings and reproducibility

Status: exploratory policy simulation, completed 30/100/1,024-profile native comparisons, and external-validation scaffolding. **No external RCT outcome has been scored and no causal or human learning-effect claim is made.**

The empirical reference learner (`learner_engine.py`) is unchanged. The historical school-group training partition uses 183,356 interactions from 3,063 learners. No held-out outcomes were used to generate the policy simulation. The assessment item pool is distinct from the practice pool, not distinct from the historical training items. There are 1,024 matched simulated profiles across eight skills. Results are conditional on the model. The model is not a causal learner model and cannot represent elapsed-time forgetting, feedback content, affect, or teacher effects. The stopping rule is not a validated mastery declaration.

| Stopping rule | Questions | Threshold reached | Sum first response seconds | Immediate assessment |
|---|---:|---:|---:|---:|
| 2 | 8.745 | 94.04% | 290.18 | 59.67% |
| 3 | 13.162 | 87.99% | 457.83 | 61.06% |
| 4 | 17.468 | 79.00% | 616.86 | 60.46% |

Both assessment contrasts' paired Monte Carlo bootstrap intervals include zero. Missing/invalid first-response durations contribute zero to the sum; it is not active learning duration. No superiority, noninferiority or human learning-effect claim follows.

The committed `results_v05.json` was reproduced exactly from the same CSV: dataset hash, training rows/students, all arm metrics and contrasts matched with no differences (`compare_results.py`). The reproduction is aggregate-only; it does not relabel the simulation as validation.

## Native IdentityOS equivalence

`native_equivalence.py` runs the same policy experiment twice:

1. on plain in-memory `Learner` objects (the reference path), and
2. on real IdentityOS identities persisted through SDK 2.1.0 pinned to `91ae328e69b3edf14491ac85c8e3b27ed5fd661f`, using `JSONFileBackend` in a dedicated empty research store.

Each matched profile is one base identity; each stopping-rule arm is an independent fork. A fresh Python interpreter loads the store, restores every fork, advances it and commits it. The parent then compares the native result to the standalone result.

Exact equality is required at three levels:

- **events**: SHA-256 of the canonical event trace;
- **checkpoints**: the final serialized `Learner` state, including PRNG state and per-skill history;
- **aggregates**: the metric list `[questions, threshold reached, seconds, assessment accuracy]`.

The traced loop is also asserted against the original `run_arm` metrics, so the harness cannot silently change simulation semantics.

| Profiles | Identities | Arm traces | Status | Mismatches |
|---:|---:|---:|---|---:|
| 30 | 120 | 90 | PASS | 0 |
| 100 | 400 | 300 | PASS | 0 |
| 1,024 | 4,096 | 3,072 | PASS | 0 |

The original 1,024-profile execution completed with exit code 0. Full measured
results are in `results_v05_native.json` and `NATIVE_EQUIVALENCE.md`.

A separate read-only audit recomputed all standalone trajectories and verified
4,096 distinct native identities, 3,072 arms and 77,184 response events. Event
hashes, final checkpoints, metrics, unchanged bases and branch lineages all match.
See `results_v05_native_audit.json`. Total elapsed was 4,691.62 s; parent/child
peak RSS was 382.13/360.33 MiB. Logical store size was 44.69 MiB (80.00 MiB
allocated file blocks, excluding directories). Restore median/p95:
469.76/815.00 ms; commit median/p95: 10.22/13.76 ms.
See `NATIVE_PERFORMANCE_NOTES.md` for bottlenecks and measurement limits.

The completed tiers pass: parent identity recorded on every fork, base checkpoint
unchanged after arm commits, committed forks reloadable, and rejection of
model-fingerprint mismatch, integrity tampering, wrong model, wrong schema, and
invalid learner transitions. The original run labels that last check
`stale_commit_rejected`, but it uses a current checkpoint and a different seed;
it does not establish native stale-CAS rejection. The new real pinned-SDK
`test_native_stale.py` separately verifies sequential stale-checkpoint rejection,
unchanged committed/sibling state, and successful retry using the current
checkpoint. This does not establish multiwriter safety.

Resource observations on one machine (illustrative, not a benchmark contract): the 100-profile tier used about 291 MiB peak RSS and 4.36 MiB of store; the 1,024-profile tier creates 4,096 identities and is correspondingly larger. Timings grow with identity count and filesystem behavior, not with raw data size. Raw student data is never written to the store.

This is an integration-equivalence claim. It is not evidence that the simulator is educationally valid, and it does not exercise the deployed production runtime, an LLM, tools, timelines, or paid inference.

## External validation and blinding

Source: <https://osf.io/59shv/> (DOI `10.17605/OSF.IO/59SHV`), Prihar et al., *Exploring Common Trends in Online Educational Experiments* (EDM 2022).

The eight OSF files were downloaded to a restricted local directory and verified against the published SHA-256 values. Only `license.txt` was opened. The paper PDF, processed outcomes CSV, dataset zip, and the two candidate design CSVs were **not** opened, extracted, or parsed. No arm mean, treatment effect, or trial outcome from this dataset has been observed by this work.

The license is non-commercial, requires citation and public outcomes, forbids de-anonymization and **redistribution**; collaborators must obtain the data from the original source. Consequently no dataset, derived per-student data, donor pool, checkpoint or identity store is committed.

See `DATASET_ACQUISITION.md` for metadata, hashes and the exact blocker history. See `INTERVENTION_SUPPORT.md` for the intervention classes the engine can represent and those it must declare unsupported. See `CUSTODIAN_PROTOCOL.md` for the independent handoff.

No trial predictions are frozen yet. `freeze_manifest.py` records the protocol hash, dataset hash and model fingerprint, and explicitly marks `predictions_frozen: false` because no custodian-certified outcome-free design manifest exists. Generating predictions without that manifest would risk contamination. A hash is tamper evidence, not proof of blinding or a trusted timestamp.

**Prior-knowledge caveat.** No specific outcome from this dataset was inspected during this work, but an analyst model may have latent prior exposure to published research. That cannot be ruled out by file separation. Any later scoring must disclose known results and must not be described as independent validation if outcomes were already known.

Do not pool incomparable endpoints/units. The current scorer uses a naive individual-randomization standard-error approximation; clustered or repeated-assignment trials need a custodian-supplied adjusted contrast schema before scoring. The simulation interval is not a predictive uncertainty interval for children.

## Failure and data handling

- Failures are reported, not converted to success. Missing SDK or missing data stops the run; the native test asserts the exact SDK version.
- No broad exception suppression was added to hide persistence or integrity failures; corruption checks fail closed.
- Single writer. Crash atomicity is only what `JSONFileBackend` provides; there is no multiwriter transaction guarantee.
- No production identity store, no production runtime, no LLM, no network inference, no TimeBack writes.

## Reproduce

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python intervention_v05.py /path/to/skill_builder_data.csv --out results_v05.json
python compare_results.py results_v05.json /tmp/reproduced_v05.json
python trial_validation.py freeze designs.json predictions.json frozen.json
python trial_validation.py score frozen.json actual_arm_summaries.json scored.json

# opt-in isolated native verification (pinned SDK)
python -m pip install 'identityos @ git+https://github.com/IdentityOS/IdentityOS.git@91ae328e69b3edf14491ac85c8e3b27ed5fd661f'
CSV=/path/to/skill_builder_data.csv PYTHON=python ./run_native_scale.sh 30 100 1024
python summarize_native.py /tmp/opencode/iel-native-runs/p*-result.json --out results_v05_native.json
python build_native_report.py results_v05_native.json --out NATIVE_EQUIVALENCE.md
python freeze_manifest.py results_v05.json /tmp/opencode/iel-native-runs/p100-result.json --out MODEL_MANIFEST_V05.json
```

92 local tests pass, including the genuine native stale-checkpoint regression.
All scale tiers ran against the real SDK. Never commit raw student data, fitted buckets,
individual traces, credentials, native store files or actual private outcomes.
