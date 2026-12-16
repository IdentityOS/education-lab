# E-TRIALS retrospective human benchmark

**Evidence class A — retrospective human-data benchmarking. Not prospective validation.**

Retrospective benchmarking on public historical randomized experiments. Not prospective validation, not classroom effectiveness, not causal identification beyond the original experiments, and not evidence that any IEL decision procedure works for children.

- Unique contrasts: 73 across 44 experiments
- Train/test: 46/27 contrasts; experiments held out whole
- Protocol SHA-256: `9f1debf54f479ed55c068373ab5a0a8ada551b1a24f5418eecec6ae34ad24909`
- Dataset: E-TRIALS / ASSISTments public OSF node (https://osf.io/59shv/, 10.17605/OSF.IO/59SHV)
- License: ASSISTments Data Terms of Use, effective 2020-10-30: cite; no commercial use; publish all outcomes; no re-identification; no redistribution. Raw records are not committed.

## Decision under the prespecified rule

Best baseline `pair_label_mean`: 0.429 material sign accuracy. Methods whose material-accuracy Wilson lower bound exceeds that point estimate: `ridge_metadata`.

Post-hoc reading of a prespecified rule on one small test set. It is not external validation and does not establish transportability.

## Results

| Method | Material sign accuracy | 95% Wilson | MAE | RMSE | 95% coverage | Abstention |
|---|---:|---|---:|---:|---:|---:|
| majority_sign | 0.238 | [0.106, 0.451] | 0.248 | 0.301 | 0.000 | 0.000 |
| global_mean | 0.238 | [0.106, 0.451] | 0.158 | 0.222 | 0.407 | 0.000 |
| pair_label_mean | 0.429 | [0.245, 0.635] | 0.154 | 0.206 | 0.259 | 0.074 |
| pair_label_shrink | 0.190 | [0.077, 0.400] | 0.154 | 0.217 | 0.852 | 0.370 |
| ridge_metadata | 0.810 | [0.600, 0.923] | 0.115 | 0.155 | 0.963 | 0.037 |

## Threshold sensitivity

| Threshold | majority_sign | global_mean | pair_label_mean | pair_label_shrink | ridge_metadata |
|---|---|---|---|---|---|
| 0.01 | 0.320 | 0.320 | 0.440 | 0.240 | 0.760 |
| 0.02 | 0.238 | 0.238 | 0.429 | 0.190 | 0.810 |
| 0.05 | 0.176 | 0.176 | 0.412 | 0.176 | 0.882 |

## Limitations

- Retrospective public archive; outcomes have been public since 2021.
- The analyst inspected aggregate effects during feasibility before freezing the protocol.
- Statistical baselines do not memorize records, but the design is class A, not prospective.
- Some experiments contribute multiple contrasts; the split is by experiment, but contrasts within an experiment are not independent.
- Normalized student learning is used as distributed; the analysis does not re-derive or validate it.
- No causal identification beyond the original randomized experiments; no classroom or transportability claim.

No raw student records are included in this report or its artifacts.
