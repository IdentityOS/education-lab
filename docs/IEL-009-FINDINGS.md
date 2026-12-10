# IEL-009 findings: synthetic policy-effect recovery
Executed 2026-12-10 UTC. **Synthetic gate PASS; human scientific validation BLOCKED.** This is not learner release v0.6 or v0.9. No restricted records, fitted student parameters, new cohort records or E-TRIALS outcomes were accessed or published for this run.

## Prospective record and actual execution
[D20 protocol](https://github.com/IdentityOS/education-lab/blob/2efb85417c1562e18eaeaf740b9f21f348708a49/docs/IEL-009-DECISION.md) committed before execution. Independent branch from main e0c946dad7ece19054782495b3262e7985438c8b; not a promotion or replacement of the v0.2 empirical reference. Three separately fitted model families: irreversible binary acquisition with distinct feedback transition probabilities (full), single shared transition probability (pooled), and no acquisition (static). Observed synthetic training sequences only; latent states never passed to fitter. 6,000 learners x 16 events in each of two worlds = 192,000 generated observations, six fits with three starts each (18/18 optimizer starts converged). 20,000 simulated target profiles x five seeds for each of four arms per model/world = 2.4 million model-arm trajectories, excluding identical-arm controls. Target prior supplied, not estimated from target outcomes. Target feature values are interpolation within training range; not semantic novel content.

Actual local Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1. Prediction 10.02 s elapsed, peak process RSS 129,900 KiB; score 1.35 s, peak 122,764 KiB. Initial unsupported streaming command did not execute, retried normal process without changing the protocol. No scoring-driven model changes. Four unittest checks passed in 0.006 s (policy response dependence, manual forward likelihood, exact oracle positive/null/reversal, equal-arm/no-acquisition control).

## Reproduce
From research/iel009, using the recorded environment:
```sh
python -m pip install numpy==2.3.5 scipy==1.17.0
python -m unittest -v test_policy_recovery.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python policy_recovery.py predict /tmp/iel009-frozen.json
sha256sum /tmp/iel009-frozen.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python policy_recovery.py score /tmp/iel009-frozen.json --expected-sha "$(sha256sum /tmp/iel009-frozen.json | cut -d' ' -f1)" --out /tmp/iel009-scored.json
# Score the archived original predictions against the archived original digest:
python policy_recovery.py score frozen.json --expected-sha b9b6154829a55b76dffbbb4f4623b586155125adaf990caad3daf422746eb547 --out /tmp/iel009-archive-rescore.json
```
Re-fitting may differ in numerical details across platforms; compare tolerances and full metrics, not merely a hash. Original executed source SHA-256 27dd418bbda462e549ba9f3b8d7cc25ca7742591ecb19086663a1607a5b19157; Git blob dc39184cab26131fd3072e2a609462e975480c94. Archived frozen SHA-256 b9b6154829a55b76dffbbb4f4623b586155125adaf990caad3daf422746eb547; Git blob 03146a020be54bb0ed7e7a7dc759e4485fb184c2. Original scored SHA-256 205d458efd4fce52032035260ae467d5dd89042432aff29dcdb618791e300a80; Git blob 1eaa161c1515895fe4513e341cd601b82a3ea9bc. All three remote blobs verified against local executed artifacts. Initial archive transcription differed by two repeat-rate digits; corrected explicitly to byte-identical original. Local freeze was created and hashed before local score; source and artifacts were archived remotely afterwards. This is execution-order provenance, not a public pre-outcome prediction timestamp or independent blinding. Truth parameters were known to experiment designers.

## Results
All scores are percentages of expected immediate unassisted assessment correctness, averaged over four synthetic items. All contrasts and errors below are percentage points (pp), rounded. Complete unrounded outputs, fits, seeds, arm scores and repeat rates are in [frozen.json](../research/iel009/frozen.json) and [scored.json](../research/iel009/scored.json).
| World/model | Fixed no feedback | Fixed feedback | Reactive no feedback | Reactive feedback |
|---|---:|---:|---:|---:|
| Positive exact truth | 53.7973 | 74.8406 | 56.0551 | 77.3745 |
| Positive full | 53.7889 | 75.1508 | 55.9791 | 77.7093 |
| Positive pooled | 66.4934 | 66.4934 | 69.8064 | 69.8064 |
| Positive static | 47.7508 | 47.7508 | 47.7487 | 47.7487 |
| Null exact truth | 66.3805 | 66.3805 | 69.6745 | 69.6745 |
| Null full | 66.6218 | 66.8133 | 69.9206 | 70.0944 |
| Null pooled | 66.7183 | 66.7183 | 70.0108 | 70.0108 |
| Null static | 47.8744 | 47.8744 | 47.8713 | 47.8713 |
| Reversed exact truth | 74.8406 | 53.7973 | 77.3745 | 56.0551 |

Reversed target uses frozen positive predictions unchanged (all three models); no third fit. Contrasts: reactive feedback (primary), fixed feedback, reactive vs fixed with feedback (secondary).
| World/model | Primary estimate | Primary abs error | Fixed estimate | Fixed abs error | Policy estimate | Policy abs error |
|---|---:|---:|---:|---:|---:|---:|
| Positive truth | 21.31936 | 0 | 21.04336 | 0 | 2.53383 | 0 |
| Positive full | 21.73018 | 0.41082 | 21.36186 | 0.31850 | 2.55853 | 0.02470 |
| Positive pooled | 0 | 21.31936 | 0 | 21.04336 | 3.31298 | 0.77915 |
| Positive static | 0 | 21.31936 | 0 | 21.04336 | -0.00211 | 2.53594 |
| Null truth | 0 | 0 | 0 | 0 | 3.29397 | 0 |
| Null full | 0.17377 | 0.17377 | 0.19154 | 0.19154 | 3.28111 | 0.01286 |
| Null pooled | 0 | 0 | 0 | 0 | 3.29246 | 0.00151 |
| Null static | 0 | 0 | 0 | 0 | -0.00310 | 3.29706 |
| Reversed truth | -21.31936 | 0 | -21.04336 | 0 | 2.25783 | 0 |
| Reversed full | 21.73018 | 43.04954 | 21.36186 | 42.40522 | 2.55853 | 0.30070 |
| Reversed pooled | 0 | 21.31936 | 0 | 21.04336 | 3.31298 | 1.05515 |
| Reversed static | 0 | 21.31936 | 0 | 21.04336 | -0.00211 | 2.25994 |

| Training world/model | Initial mastery | Guess | Mastered correctness | Easiness slope | T0 | T1 | Training log loss |
|---|---:|---:|---:|---:|---:|---:|---:|
| Positive truth | .35 | .20 | .86 | .65 | .06 | .28 | NA |
| Positive full | .350149 | .200251 | .862829 | .650871 | .058091 | .280501 | .554998 |
| Positive pooled | .349543 | .200771 | .862673 | .647487 | .168517 | .168517 | .560072 |
| Positive static | .657808 | .292660 | .783291 | .487728 | 0 | 0 | .601283 |
| Null truth | .35 | .20 | .86 | .65 | .17 | .17 | NA |
| Null full | .348878 | .201318 | .861680 | .658569 | .170546 | .172510 | .560502 |
| Null pooled | .348865 | .201321 | .861682 | .658585 | .171535 | .171535 | .560502 |
| Null static | .660432 | .295188 | .782314 | .496991 | 0 | 0 | .601663 |

Primary full-model seed range positive 21.62918 to 21.84586 pp, conditional Monte Carlo SE .04381 pp; null .15903 to .18838 pp, SE .00573 pp. Pooled/static feedback effect exactly zero at each seed by construction, not proof of well-calibrated null uncertainty. These SEs reflect simulation randomness with one fitted training sample per world, not parameter, structural, population or human effect uncertainty. Reactive repeat rates recorded in each replicate; fixed repeats zero. Oracle total probability mass verified at every practice step.

Six gates all true: positive effect >=3 pp; all three full-model contrast errors <=1.5 pp in both specified worlds; null primary <=1.5 pp; both controls worse on positive primary; exact same-arm reproducibility; exact null oracle. Reversal diagnostic deliberately outside pass gate and fails transport drastically; do not reinterpret it as pass. No changes to thresholds or model family after scoring.

## Interpretation and main issue
A known-truth fitted acquisition mechanism can recover an intervention contrast on a generated adaptive schedule with changed initial-population priors, when the true transition/emission family is correctly specified and the target mechanism is invariant. This is stronger than replay-only prediction, but also deliberately favorable: random feedback is supplied, exact target priors are given, item features are known, no unmeasured confounding, no forgetting, two independent binary skills, no human study, no independent hidden oracle. The large positive effect is invented. Shared assumptions make the exact enumeration a useful independent implementation check, not independent scientific confirmation. The controls are structurally unable to express a feedback effect; the comparison verifies sensitivity, not superiority over all realistic models. Model recovery is not established under different generative families. The reversed mechanism changes the effect sign with 43.05 pp prediction error. Main issue: structural transportability and independent human data, not simulation scale or another familiar-data log loss. No model promoted. Original 15-target historical gate remains a failed release gate; new synthetic gate is separate and cannot replace it.

## Review dispositions and next decision
Accept schedule replay limitation, low-tail misfit, unresolved trait calibration, dataset reuse and engineering/science distinction. Qualify schedule claim because prior response-driven IEL-007 and stopping-policy v0.5 runs exist, though not validated; new learners drawn from an estimated prior are not inherently a prior/posterior mismatch, but v0.3 conditional MAP does not estimate population likelihood and generation-only switches cannot isolate refitted mechanisms. Qualify adjusted-10 historical result as a diagnostic on previously examined regression holdouts, not a selected development winner. Do not treat every earlier study as identical splits (v0.3.2 school folds and calibration pilot; IEL-007/008 different denominators), or claim a model known to fail historical fidelity is intrinsically worthless for independent falsification. Correct README indexing in separate public documentation; preserve all earlier failed targets and no unsupported promotion.

Next: prioritize authorized independent cohort acquisition and outcome-free design manifest from independent custodian; validate source mapping, endpoint, target priors, uncertainty and clustering, and only then freeze trial-specific predictions without inspecting outcomes. If access remains blocked, a prespecified synthetic misspecification/robustness challenge may diagnose failure without claims about humans. Historical trait refit with proper marginal likelihood and refitted ablations under the original unchanged 15-target gate is a separate unresolved calibration track, not done here. Do not proceed to a human-facing recommendation or further native integration on this result.
