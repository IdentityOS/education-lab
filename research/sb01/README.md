# SB01 | What can the frozen practice learner support?

**16 December 2026 • Internal research report • Keep the platform frozen**

[All 100 cases](CASES.md) · [Decision and source list](protocol.md) · [Machine-readable results](atlas.json) · [Equal-budget comparison](equal_budget.json) · [Archive audit](archive.json)

The lab reproduced its own simulations. Its practice learner failed a second mathematics spacing comparison and could not recover the shape of a published recall curve. In a separate test, keeping two quiz scores improved predictions over one short quiz. That advantage disappeared once the comparison received the same number of questions. None of these tests establishes the incremental value of IdentityOS over another storage system.

## What the denominator means

We screened 100 literature-motivated questions, including variations and controls. We ran 55 with the frozen practice learner. Only six are direct comparisons to published patterns, all retrospective approximations from **two papers**. The others comprise 36 synthetic probes, 11 engineering controls and two synthetic holdout tasks. There are no independent human replications. The planned E/R/D/N/U labels are roles in the question set. Do not convert them into counts of verified findings, disputed studies or independent samples.

| Domain | Published comparisons | Synthetic including holdout | Controls | Unsupported |
|---|---:|---:|---:|---:|
| Spacing | 5 | 3 | 1 | 1 |
| Forgetting | 1 | 6 | 1 | 2 |
| Retrieval | 0 | 0 | 1 | 9 |
| Cognitive load | 0 | 0 | 1 | 9 |
| Personalization | 0 | 7 | 0 | 3 |
| Motivation and attention | 0 | 0 | 1 | 9 |
| Transfer | 0 | 5 | 1 | 4 |
| Feedback | 0 | 0 | 2 | 8 |
| Individual differences | 0 | 9 | 1 | 0 |
| Longitudinal inference | 0 | 8 | 2 | 0 |

A control under a domain provides no evidence of subject-matter proficiency. Forty-five cases lacked a faithful mapping. We inspected the practice state, exercised the missing event names in both blocks and confirmed rejection. This finding applies to the currently installed practice learner. The extension system could host other models. An omitted mechanism is different from an estimated zero effect. Outcome awareness, purposive selection and repeated use of the same seeds preclude a general accuracy percentage.

## Historical comparisons

[Cepeda et al. 2008](https://laplab.ucsd.edu/articles/Cepeda%20et%20al%202008_psychsci.pdf) found best sampled recall gaps of 1, 11, 21 and 21 days at delays of 7, 35, 70 and 350 days. With two one-item exposures, identical mode parameters and the paper's gap grids, both blocks preferred zero at the first three delays. At 350 ticks every prediction rounded to the 12% floor. Mathematically, with positive decay and a fixed second gain below one, increasing the gap only diminishes residual mastery before the second exposure. Durability after a fixed number of items is gap-independent. No positive time conversion can create an interior maximum here. The one-item approximation omits the actual training procedure. This is a shape diagnostic.

[Rohrer and Taylor 2007, experiment 1](https://gwern.net/doc/psychology/spaced-repetition/2007-rohrer.pdf) reported 74%, 49% and 46% for spaced, massed and light massed practice. S05 and F07 share the massed arm. Exposure counts and timing are approximated. Solved examples, prior success exclusions and individual trial data are absent. We use reported means, without claiming exact treatment effects.

| Ticks/week | Spaced minus massed, pp | Four minus two massed, pp |
|---|---:|---:|
| Published | +25 | +3 |
| 1, primary | −12.41 | +8.76 |
| 2 | −12.43 | +7.83 |
| 4 | −11.54 | +6.25 |
| 8 | −8.42 | +3.95 |

The primary absolute errors are 37.41 and 5.76 pp versus 25 and 3 for zero. The extra-practice contrast had the right sign but was statistically inconclusive in the paper. No scale selection. This study shares authors and related materials with SD01. The evidence is insufficient to estimate an error rate across classrooms.

## Do repeated measurements help?

L09 used 128 training and 128 held-out synthetic learners. Adding eight responses at tick one reduced mean absolute error predicting expected tick-eight performance by 0.168 pp (paired bootstrap interval −0.305 to −0.038). The first comparison doubled the response budget. The [follow-up decision](followup.md) specified an equal-budget check before drawing fresh learners.

| Observation strategy | Test MAE in pp |
|---|---:|
| Training mean | 2.078 |
| Eight at intake | 1.824 |
| Same eight repeated at the same tick | 1.824 |
| Sixteen at intake | 1.684 |
| Two halves of intake as separate predictors | 1.683 |
| Eight now and eight one tick later | 1.696 |
| Same two quizzes pooled | 1.697 |
| Sixteen at tick one | 1.750 |

For 1,024 training and 2,048 held-out seeds, the primary difference was +0.011 pp (95% paired bootstrap −0.030 to +0.053). No demonstrated advantage or formal equivalence. The assessment stream reuses draws at identical time, seed, skill and item index. Repeating that quiz cannot provide independent evidence. The full-state oracle is privileged and uses the generating equation. The endpoints are latent expected scores under a stationary simulator, not observed human learning.

## Other diagnostic findings

- Both blocks passed all 11 controls. These cover isolation, ordering, measurement and time partitioning. B07 confirms exact quiz reuse, a limitation if the researcher expects a fresh parallel form.
- With the same initial eight-item total, the largest spread in expected later target scores after practice was 4.78 and 4.73 pp across the two blocks. This is score ambiguity. It does not prove unidentifiable model parameters.
- Four massed items closed 45.30% of remaining headroom for everyone. Lower initial mastery predicted bigger absolute gains perfectly. Such apparent heterogeneity is possible with identical fractional rates. No inference about real learners follows.
- Under equal total items, targeting the lower-scoring half gave −0.61 and −0.57 pp against uniform practice at tick four. The selection rule is imposed by the analysis. Intervals in the JSON for rank-based allocations condition on the realized ranking and do not reassign ranks in resamples.
- L10 made 27 decisions in 128 cases, all skips, with one error and 101 abstentions. Always reviewing made 115 errors. As an additional check, always skipping would make 13. Comparing raw error counts with unequal coverage overstates selective performance. No evidence of a generally useful policy.

## Archived human contrast audit

[Public E-TRIALS source](https://doi.org/10.17605/OSF.IO/59SHV). Existing aggregate predictions only. These metadata methods are separate from the persistent learner. No participant data downloaded or redistributed. Errors use normalized learning units. MAE weights each contrast, then separately each experiment equally.

| Method | MAE | Equal-experiment MAE | Material direction correct /21 | Abstentions /27 | Recorded intervals covering observed estimate /27 |
|---|---:|---:|---:|---:|---:|
| Zero | .1485 | .1148 | 0 | 27 | unavailable |
| Global mean | .1582 | .1196 | 5 | 0 | 11 |
| Majority sign | .2482 | .2064 | 5 | 0 | unavailable |
| Pair label mean | .1544 | .1200 | 9 | 2 | 7 |
| Pair label shrinkage | .1542 | .1173 | 4 | 10 | 23 |
| Ridge metadata | .1146 | .0932 | 17 | 1 | 26 |

Ridge improved MAE in 8/14 experiment groups. The paired difference versus zero was −0.02165 (14-cluster bootstrap interval −0.05406 to +0.01033). Material signs were 15/16 positive and 2/5 negative. A constant positive prediction would score 16/21. Intervals differ in construction and shrinkage uses held-out uncertainty. These counts cannot certify calibration. See the [previous leakage audit](../../docs/workbench/BENCHMARK-AUDIT-2026-12-16.md).

## Decision and remaining evidence

Keep the implementation frozen. Seek unseen randomized contrasts from separate research teams and equal-budget learner histories. Hold out entire studies and record eligibility, feature timing and custody before scoring. The exact two-sided sign-test example first reaches 80% power at 90 independent discordances with 65% conditional wins (actual power 81.23%, size 4.46%). This is neither 90 questions nor a universal sample target. Discreteness can reduce power at some larger sizes. A real protocol needs its own effect, discordance rate, clustering and stopping rule.

## Reproduction record

Plan commit 93917db66e8516c7e5831a2db5d81a96c8840d4a. Main results and second plan 8ecccd19828ff7ef48a1b9d82733f4b0621c1121. Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0. Use a clean checkout of this branch and pinned sibling IdentityOS checkout as specified in the protocol. From repository root:

~~~sh
set -eu
export PYTHONPATH="$PWD:$PWD/../idos"
d=research/sb01
tmp=$(mktemp -d)
python "$d/collect.py" "$tmp/main"
python "$d/score.py" "$tmp/main/data.jsonl" > "$tmp/atlas.json"
python "$d/verify.py" "$tmp/main/data.jsonl"
python "$d/archive.py" > "$tmp/archive.json"
python "$d/equal_budget.py" "$tmp/equal" > "$tmp/equal_budget.json"
for f in atlas archive equal_budget; do cmp "$d/$f.json" "$tmp/$f.json"; done
~~~

Two fresh native stores on the same host returned byte-identical main observations (SHA-256 a5415a7aa6f2b083309b627c23892d6fda9011ac34a50718ac82c9ba8070afc1). Main runs took 56.4 and 55.9 seconds and approximately 356 MiB disk each. Equal-budget runs took 18.4 and 18.7 seconds and 66 MiB each, with matching outputs. No simulation retries or excluded seeds. The I05 secondary SD correction is recorded in the follow-up. A separate calculation checked 38,400 expected scores conditional on the same initial mastery and double-checked the planning calculation. Exact byte matches can vary by numerical environment. No browser testing, new platform code, deployment or independent reproduction.
