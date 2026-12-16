# E-TRIALS retrospective human benchmark

**Benchmark ID:** `etrials-retrospective-v1`
**Evidence class:** A — retrospective human-data benchmarking (see
`docs/validation/OUTCOME-LEAKAGE-AUDIT.md`)
**Protocol:** `workbench/human/protocol.json`, SHA-256
`9f1debf54f479ed55c068373ab5a0a8ada551b1a24f5418eecec6ae34ad24909`
**Frozen:** 2026-12-15
**Executed:** 2026-12-15
**Artifacts:** `workbench/human/results/etrials-retro-1/`

## Question

Can metadata-only, experiment-level baselines predict the sign and magnitude of
randomized instructional contrasts in the public E-TRIALS archive better than a
no-effect baseline, on experiments not used to fit them?

This is a retrospective benchmark on public historical randomized experiments.
It is **not** prospective validation, not classroom effectiveness, not causal
identification beyond the original experiments, and not evidence that any IEL
decision procedure is safe or effective for children.

## Data and license

- Source: E-TRIALS / ASSISTments public OSF node, <https://osf.io/59shv/>,
  DOI `10.17605/OSF.IO/59SHV`.
- Terms of use (effective 2020-10-30): cite the dataset, noncommercial use only,
  publish all outcomes, make no attempt to re-identify students, do not
  redistribute the data. Collaborators must obtain it from the source.
- Files and hashes are frozen in the protocol. Raw student records are **not**
  committed and are **not** included in the artifacts. Only experiment-level
  aggregates and predictions are stored.
- Processed data: 76,921 rows, 50 experiments, 101 contrast pairs. After
  collapsing duplicate contrast rows with identical student/outcome fingerprints
  and requiring at least 50 students per arm, 73 unique contrasts across 44
  experiments remain.

## Design

- Unit: one unique randomized two-arm experiment-by-contrast pair, aggregated to
  the student level.
- Outcome: `normalized_student_learning` exactly as distributed; effect =
  mean(condition 1) − mean(condition 0); Welch standard error.
- Materiality: |effect| ≥ 0.02, with 0.01 and 0.05 reported as sensitivity. The
  threshold was fixed before scoring.
- Split: whole experiments, ordered by `sha256(seed + "|" + experiment_id)`;
  first 30 eligible experiments train, the rest test. This yields 46 train and 27
  test contrasts across 30 and 14 experiments.
- Methods, all fixed before scoring: `majority_sign`, `global_mean`,
  `pair_label_mean`, `pair_label_shrink` (empirical Bayes), `ridge_metadata`
  (ridge on log sample size, train-seen research-question category and contrast
  tokens; penalty 1.0).
- Success rule: no method is declared successful unless its material sign
  accuracy Wilson lower bound exceeds the best baseline's point estimate.

## Results

Test set: 27 contrasts, 21 of them material.

| Method | Material sign accuracy | 95% Wilson | MAE | RMSE | 95% interval coverage | Abstention |
|---|---:|---|---:|---:|---:|---:|
| majority_sign | 0.238 | [0.106, 0.451] | 0.248 | 0.301 | 0.000 | 0.000 |
| global_mean | 0.238 | [0.106, 0.451] | 0.158 | 0.222 | 0.407 | 0.000 |
| pair_label_mean | 0.429 | [0.245, 0.635] | 0.154 | 0.206 | 0.259 | 0.074 |
| pair_label_shrink | 0.190 | [0.077, 0.400] | 0.154 | 0.217 | 0.852 | 0.370 |
| ridge_metadata | 0.810 | [0.600, 0.923] | 0.115 | 0.155 | 0.963 | 0.037 |

Cluster-bootstrap 95% intervals for MAE (resampling test experiments):
`ridge_metadata` [0.063, 0.167], `pair_label_mean` [0.082, 0.219],
`global_mean` [0.082, 0.224].

Threshold sensitivity for `ridge_metadata`: 0.760 at 0.01, 0.810 at 0.02,
0.882 at 0.05. `pair_label_mean`: 0.440 / 0.429 / 0.412. The ranking is stable,
but the absolute level moves with the materiality threshold.

Under the prespecified rule, `ridge_metadata` clears the best baseline
(`pair_label_mean`, 0.429): Wilson lower bound 0.600 > 0.429. This is a post-hoc
reading of a prespecified rule on one small test set. It is **not** external
validation and does not establish transportability.

## What this does and does not show

Shows:

- The pipeline executes end to end on a legally usable public human dataset.
- Experiment-level metadata carries real signal about contrast direction in
  held-out experiments: 17/21 material test contrasts have the correct sign for
  the ridge method.
- A simple no-effect or majority-sign baseline is inadequate.

Does not show:

- That the method will work on a future experiment, a new population or a new
  contrast label.
- That IEL-011's guarded selector is validated. IEL-011 selects synthetic designs
  using a fitted learner bank; this benchmark does not consume those designs.
- That any model of a child is accurate. No individual-level model was fitted.
- That the archive's normalization is valid for the intended use; it is used as
  distributed.

## Contamination and provenance disclosure

- Outcomes have been public since 2021. A statistical model does not memorize
  records, but a human analyst can. The analyst inspected aggregate effects by
  contrast during feasibility **before** freezing this protocol. The benchmark is
  therefore exploratory/retrospective and cannot be described as fully
  prespecified confirmatory work.
- The first implementation run used the test set's category labels when building
  the design-matrix vocabulary. That is metadata, not outcomes, but it is still a
  transductive detail. The implementation was corrected to use train-only
  categories before the recorded results. The metrics were unchanged at four
  decimal places; both runs are documented here rather than hidden.
- The dataset is a convenience archive of experiments run by others, not a random
  sample of instructional decisions. Estimates describe this archive.

## Reproduction

```sh
# Obtain the four files from https://osf.io/59shv/ into one directory, then:
python -m workbench human --data-dir /path/to/etrials --out /tmp/etrials
```

The run refuses to proceed if any file hash differs from the frozen protocol. The
outputs are `results.json`, `report.md`, `per_contrast.json` (experiment-level) and
`predictions.json` (experiment-level predictions; CSV copies are written locally but
are gitignored by the repository-wide `*.csv` rule). No student-level rows are
written.

## Next scientific step

The unresolved comparator is a real Model Human Learners implementation. It was
not available in a verified public form during this mission, and this benchmark's
contrast-prediction task is not established as compatible with it. The honest
next step is a protocol that defines a shared prediction task before either method
is run, not a post-hoc comparison.

## December 16 post-hoc audit

See [benchmark audit](BENCHMARK-AUDIT-2026-12-16.md) for experiment-clustered uncertainty, constant-positive diagnostic, metadata ablations and code review. The original protocol and results are retained. Do not treat the original success rule as proof of superiority.
