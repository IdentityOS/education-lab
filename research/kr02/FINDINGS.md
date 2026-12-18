# KR02 findings
Frozen source 51123b7575ecc17bfe2c6e1dcd04c4af76520d7e. [CI run 49988660034](https://github.com/IdentityOS/education-lab/actions/runs/49988660034): scientific job 154086720420 completed with two byte-identical outputs, [artifact 17086340951](https://github.com/IdentityOS/education-lab/actions/runs/49988660034/artifacts/17086340951), ZIP SHA256 d04b1ec922efa693ab3b70ee8437488633eeaefda7a5c0dd6bce9118ef9cda54. Native job 154086719845 completed, [artifact 17085108757](https://github.com/IdentityOS/education-lab/actions/runs/49988660034/artifacts/17085108757), ZIP SHA256 a0f165b76bd5f615dde600c9644caad9a28cecf9d523b81f7f7363124f74d36e. Results inspected from actual CI logs.
## Results at 24 observations
All counts per 11000 queries, abstention not correct. 
| Regime | Linear correct | Kernel correct | Adaptive unchecked correct | Guard correct | Guard wrong | Guard abstain |
|---|---:|---:|---:|---:|---:|---:|
| Stable |11000|11000|11000|10999|0|1|
| Offset |11000|11000|11000|11000|0|0|
| Slope |11000|11000|11000|11000|0|0|
| Step |7710|10000|9845|7098|786|3116|
| Noisy stable |10208|8202|9533|6185|707|4108|
| Noisy shift |10214|8202|9346|6080|898|4022|
| Unseen wave |2740|10653|10653|0|0|11000|
| Unseen double step |2339|8997|8813|63|14|10923|

All three scientific gates FAIL. Wrong/all >5% in multiple regimes and at both budgets (12-observation double step 2307/11000 =20.97%; 24-observation noisy shift 898/11000=8.16%). At 24, unseen wave coverage and accuracy zero; unseen double step coverage 77/11000=.70%, accuracy 63/11000=.57%. Kernel baseline achieves 96.85% and 81.79% respectively; guard loses 96.85 and 81.22 pp. At 24, noisy shift linear 92.85% vs guard 55.27%; noisy stable stale 100% vs guard 56.23%. Replicate noise estimates average .486 vs true .5 and 1.944 vs true 2, but more accurate noise estimate can expose structural mismatch and trigger excessive abstention. At 12 the CV residual proxy conflates noise and model misspecification; it is not an independent noise estimate. No superiority or calibrated safety claim.
## Native result
512 backend-version recovery checks passed: 128 synthetic IDs x 2 versions x 2 stores, separate writer and reader subprocesses. Canonical payload hashes, prediction replay at x=7 and native parent hashes verified. This is a narrow version-record durability/parity test, not end-to-end integration of the learned KR02 models; no crash or power-loss test, no superiority over ordinary JSON. CI SDK pin checked.
## Limitations and next decision
1000 seed IDs reused across regimes/budgets; 16000 scenario-budget trials, 880000 scored method-query opportunities, not independent humans. Historical affine map given to all methods; no active probe selection. The residual kernel is a strong comparator in nonlinear regimes and regression in noisy regimes. Do not add another bespoke confidence guard based on these same test results and call it confirmation. Next design: separate calibration from untouched confirmation, compare noise-aware shrinkage/regression/kernel mixture with simple baselines and risk-coverage curves at preregistered operating points, include unseen domains, integrate actual selected model state into versioned replay. No human data or cognitive fidelity established. Original milestone score not changed.
