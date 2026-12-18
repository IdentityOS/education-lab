# Post-hoc E-TRIALS benchmark audit (2026-12-16)

Scope: inspected committed per_contrast.json, predictions.json, protocol.json and etrials.py at f6c4c099d1faf48bf8d6433bdf2a6b35445d5a59. This is an aggregate-artifact reanalysis, not an independent raw-data reproduction or fresh confirmation. Preserve the frozen protocol and recorded results.

- 27 test contrasts, 21 material, from only 10 experiments with material contrasts. Ridge 17/21, original best simple baseline 9/21. Constant positive (post-hoc diagnostic, not a train-selected comparator) 16/21. Training material contrasts 17 positive, 24 negative. Nine of 21 material contrasts have observed outcome intervals excluding zero; estimated effect signs are noisy targets.
- Resampling the 10 experiment clusters with replacement (20,000 draws, seed 20261216, contrast-weighted accuracy) yields exploratory percentile intervals for ridge [0.625, 0.952] and paired ridge-minus-pair-label-mean [0.143, 0.600]. With a fixed paired baseline and symmetric cluster-sign-flip null, enumerating all 2^10 sign assignments gives two-sided p=0.0625. These are post-hoc diagnostics, not confirmatory inference; the published Wilson interval treats dependent contrasts as independent and the comparison against a baseline point estimate is not a valid superiority test.
- Refit ridge (penalty 1, intercept unpenalized) from rounded archived aggregates: full 17/21, MAE 0.11461; no sample size 17/21, 0.11318; no pair-label tokens 15/21, 0.10572; tokens alone 17/21, 0.11422; category alone 15/21, 0.10618; sample size alone 4/21, 0.15784. No held-out model selection is justified. Label-token conventions could explain performance; sample size is not necessary and may be unavailable pre-intervention.
- Code audit: load_contrasts counts rows after filtering missing outcomes rather than explicitly enforcing one row per student per arm. Verify uniqueness, randomized assignment and missingness with authorized source data; do not assume complete-case means are unbiased. It loads the conditions file only for hash validation, so contrast orientation and condition semantics need verification. The shrinkage comparator uses held-out standard errors for interval width, an unavailable pre-outcome feature. Protocol promises clustered coverage intervals but code only bootstraps MAE. These issues require a versioned future protocol, not silent alteration of archived artifacts.
- Decision: no claim of predictive superiority, causal transportability or validated IEL selector. For a future shared prediction task freeze feature availability, intervention orientation, eligibility, estimands, clustered paired tests, materiality and strong baselines before outcomes are accessible. Independent custody remains required.

## Additional diagnostics and final audit disposition

Recomputed from the pinned aggregate artifacts (Git blobs `e3c6e12af319d363c2222ae0af6fa95833c8918b` and `dc1a9354b6ba47b08e5a68b79c69e9ec1a0b4b61`, integrated revision `ceaccc69c60b16430aa1782a6a273a61a72914e7`). No student-level records were retrieved or redistributed during this review.

| Method | Positive correct (of 16) | Negative correct (of 5) | Balanced accuracy | MAE (all 27 contrasts) |
|---|---:|---:|---:|---:|
| Metadata ridge | 15 | 2 | 0.66875 | 0.11461 |
| Pair-label mean | 6 | 3 | 0.48750 | 0.15444 |
| Global mean | 0 | 5 | 0.50000 | 0.15821 |
| Majority sign | 0 | 5 | 0.50000 | 0.24818 |
| Pair-label shrinkage | 1 | 3 | 0.33125 | 0.15422 |
| Constant positive (post-hoc diagnostic only) | 16 | 0 | 0.50000 | not defined for a sign-only rule |

Abstentions count as failures for each class. Ridge correctly classified all 9 material contrasts whose archived normal intervals exclude zero; this is a post-hoc subset, not a new test or evidence of correct latent causal effects. A genuine zero-effect numerical comparator was absent from the original five methods; its retrospective MAE is 0.14845. The original report must not imply that a no-effect comparator was tested originally. The 0.02 threshold is an exploratory normalized-score convention, not an established meaningful educational difference.

### Severity and disposition

- **Major, unresolved:** row-versus-student aggregation, assignment unit, orientation, duplicate/conflicting arm membership, missing outcomes and normalization require source-file and study-design verification. Complete-case means need not identify an intention-to-treat effect. OSF node could not be opened through the web retrieval tool, and the local OSF API download attempt failed DNS resolution. Do not claim the raw-data audit was performed. The original study archive and data terms: https://osf.io/59shv/ and https://www.etrialstestbed.org/resources/terms-of-use .
- **Major, corrected interpretation:** contrast-level Wilson interval and original baseline-point comparison do not establish paired superiority; only 10 material experiment clusters, post-hoc paired sign-flip p=0.0625 under its symmetry assumption. Report estimates descriptively, including balanced accuracy and uncertainty.
- **Major, unresolved for prospective use:** confirm that each label, category and covariate exists at decision time and is not constructed using outcomes. Shrinkage interval code uses held-out outcome standard errors; it also borrows ridge residual width. Published intervals are not demonstrated prediction intervals for true treatment effects. Coverage metric counts unavailable intervals as uncovered and does not implement the promised cluster-bootstrap coverage intervals.
- **Major, unresolved for scientific use:** define the target outcome and units with the partner, validate label orientation and test on unseen experiments with outcome custody. No evidence here validates IEL-011 or a child model.
- **Minor, corrected reporting:** distinguish sign-only and numerical baselines; preserve original materiality convention as historical, add a future domain-justified threshold. Threshold-sensitivity results are not independent confirmation; the abstention cutoff remains 0.02 in the original code.

**Verdict:** aggregate-artifact and code audit complete; raw-source validation blocked; retrospective result exploratory and inconclusive. No revised confirmation, no altered original protocol, no scientific promotion. The follow-on [external evaluation plan](../validation/INDEPENDENT-RESEARCHER-EVALUATION.md) specifies how to resolve these issues. Reproduce the aggregate-only diagnostics with `python scripts/audit_etrials_aggregates.py` (standard library; no raw data required). This is a post-hoc analysis of existing results, not IEL-012.
