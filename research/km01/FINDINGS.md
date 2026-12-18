# KM01 findings
Frozen source 9bf6820ea646d07859964b7e4c6f73a7311ce68c. [CI run 49989743772](https://github.com/IdentityOS/education-lab/actions/runs/49989743772), job 154090232090: successful fit/tune/confirmation, byte-identical summary and fitted-state outputs on two runs, native recovery and replay succeeded. [Artifact 17085688929](https://github.com/IdentityOS/education-lab/actions/runs/49989743772/artifacts/17085688929), ZIP SHA256 d5138a46c3ec8899c5436b1bd4184a71214f15566509054072d01afccc80f860. Actual log results inspected.
## Confirmation
| Confidence method | Brier | ECE | Coverage | Error among answers |
|---|---:|---:|---:|---:|
| Constant fit accuracy |.0702963|.0181708|0%|undefined|
| Raw heuristic |.1830285|.3248680|69.7003%|5.7837%|
| Model-kind empirical |.0676215|.0076010|40.3906%|1.7162%|
| Logistic calibrated |.0690405|.0095186|52.0227%|4.7756%|

Same point predictor for all methods. Threshold .925 for logistic and model-kind, .5 raw, 1.01 constant (no feasible tuning grid threshold). All figures descriptive, not risk guarantees. Logistic ECE passes <=.05, Brier fails to beat model-kind, per-regime conditional risk/coverage gate fails. Pooled error below 5% masks severe subgroup failures.
| Regime | Underlying accuracy | Logistic coverage | Logistic error among answers | Answered | Wrong |
|---|---:|---:|---:|---:|---:|
| Stable |100%|54.22%|0%|4771|0|
| Offset |100%|95.85%|0%|8435|0|
| Slope |100%|74.22%|0%|6531|0|
| Step |89.38%|45.07%|2.07%|3966|82|
| Noisy stable |88.19%|13.75%|18.02%|1210|218|
| Noisy shift |85.16%|37.26%|16.44%|3279|539|
| Unseen wave |96.72%|44.03%|3.33%|3875|129|
| Unseen double step |80%|51.78%|17.14%|4557|781|

Logistic meets both subgroup criteria in only offset and slope. Among noisy stable answers, error is worse than underlying predictor error (18.02% vs 11.81%), showing that confidence ranking is unreliable there, not just an operating threshold problem. All calibration metrics pooled by query with equally sized synthetic regimes; not independent trials or evidence of human metacognition. Thresholds tune on familiar regimes pooled; no per-regime guarantee. Held-out families are two known synthetic scenarios, not arbitrary unknown shifts. No uncertainty intervals or independent statistical inference here. ECE and Brier do not measure the same property as risk-coverage. Stronger empirical model-kind baseline wins Brier and ECE but has lower coverage at its selected threshold; different coverage means pooled risks not directly comparable. Do not claim general superiority. 
## Native state recovery
64 actual fitted model states, old affine maps, current coefficients or kernel rows, near-model state, evidence, learned calibration weights and threshold persisted via native JSONFileBackend pinned to 9e12b149b76a5c1ee57c694e3d5571194f2c56a6 and ordinary atomic JSON. Separate writer/reader processes verify payload and parent hashes against original, then JS replays all 704 native-recovered predictions, probabilities and answer decisions exactly. Ordinary JSON verified equal payload, not independently re-executed. This is fitted-state parity, not superiority, full runtime integration, crash durability or validated human learning. No participant information.
## Decision
Stop serial tuning against the same synthetic family. Next priority: externally grounded human task definitions and frozen prediction protocol; if doing another synthetic calibration study, use independent domains, explicit group/shift risk auditing and matched-coverage comparison. Do not promote original milestone on synthetic gates. Original readiness unchanged pending separate verified evidence.