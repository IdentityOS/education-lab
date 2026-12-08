# v0.3 research verdict: do not promote

The trait/state hypothesis did not pass the prespecified regression gate. The full model has a smaller low-tail error than v0.2, but larger mean normalized error on both partitions. Student: 14/15 to 11/15; school: 9/15 to 6/15. This is an informative negative experiment, not a validated cognitive upgrade.

## Mechanism
A regularized logistic model estimates correctness using cross-fitted item difficulty, a persistent random learner intercept, log skill exposure, last skill correctness, and an exponentially weighted residual of recent performance. Residual recurrence is s_next = 0.75*s + 0.25*(correct - item_probability). Stable traits are sampled from a zero-mean Gaussian; the SD is selected on nested development splits. Correctness is sampled first, then response time, hints and attempts jointly from training-only conditional event pools. The random intercepts of real training students are discarded. The Gaussian prior, decay constant, pooling structure, and fidelity tolerances are engineering assumptions, not validated psychological parameters. No cognitive or neurological variables are measured.

## Results
See results_v03.json for complete aggregate metrics and five replicates. Both chosen final fits converged. One unselected school development fit (SD 1.5) reached iteration limit. The initial command timed out; student results were preserved, school development search repeated identically, then the school test completed. Last invocation timing is not total experiment timing. No parameters were changed after inspecting test results. Ablations remove inputs at generation rather than refitting, so they may be off-distribution; no-dynamic also changes the conditioning of ancillary event sampling. They are diagnostic rather than causal attribution.

## Interpretation and next steps
- The low-performing tail improves but still fails badly on the school partition. The full model underpredicts correctness and first-skill performance. Do not merge as a replacement for v0.2.
- Removing the sampled trait lowers normalized error relative to the full model in both partitions, suggesting the trait distribution is poorly calibrated. Investigate mixed-effects marginal likelihood, school/population shifts, and calibration of item difficulty for new learners on development data only.
- Separate stable between-person differences from within-person changes using independent longitudinal data. Use truly unseen external data for confirmation; the current partitions have already informed model design.
- Tests show exact restart, isolation, bounded state under forced errors, and recovery under forced successes. They do not prove human-like recovery, real forgetting, or causal learning.
- Training schedules and real test question schedules may encode adaptive tutor choices. Generated response tuples draw from training data, not from held-out outcomes. This is conditional behavioral simulation, not a privacy-guaranteed synthetic data release; fitted donor pools and generated individual trajectories must not be published.

Sources for conceptual motivation (not claims of implemented ACT-R or BKT): https://doi.org/10.1145/3569576 and https://doi.org/10.1016/j.caeai.2024.100292.
