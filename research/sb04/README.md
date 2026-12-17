# SB04 | Does the timing of earlier work improve prediction?

[Plan frozen before scoring](https://github.com/IdentityOS/education-lab/commit/104491e7a3089a3ecf27956c2ca915ef715ba614). Retrospective analysis, December 16, 2026. No platform changes.

We trained on 63,660 eligible follow-up submissions in 2013. We predicted whether a submitted assignment would score at least 40/100 for 5,950 other learners in 2014J (28,348 follow-ups across six shared modules). Each learner has equal weight. Lower is better.

| Predictor | Brier | Mean log loss |
|---|---:|---:|
| Module training rate | .037609 | .16278 |
| Previous numerical score and module | .038759 | .15443 |
| Bayesian knowledge tracing | .037154 | .16104 |
| Prior pass and miss counts with module (PFA) | .036176 | .15437 |
| PFA with timing | .035803 | .15287 |

Timing plus history cut Brier error 4.80% relative to module rate, absolute difference −.001806 (approximate paired 95% interval −.002386 to −.001226). Adding timing to PFA alone reduced error by .000373 (.000119 to .000626). See [all results](results.json), including intervals conditional on the fitted models. They ignore shared course shocks and multiple comparisons.

**Why the average is misleading.** Timing beat plain PFA in three of six modules. In BBB it lost to the module rate (.02412 vs .02267). Last score beat every other model in five modules but lost badly in BBB (.03823), and was worst overall on Brier despite beating the baseline on log loss. Check shifts in assessment difficulty and calibration on fresh data before choosing a model by course. No post-hoc switching on these outcomes.

IdentityOS restored the same ordered records through a fresh backend before fitting. Exact round-trip checks passed. This demonstrates portable input within this setup. A different storage layer could provide the same information. No LLM, production identity or provider migration was tested.

Module is a coarse skill proxy. BKT fits per-module prior, learning, guess and slip by multistart likelihood with no forgetting. Logistic models share slopes across modules. Recent PFA adds log(1 + days since previous submission) and counts decayed with a 30-day half-life. The last-score model sees finer grades. The models have different assumptions and inputs. Marks might arrive after the next submission. We lack grade-release timestamps. The result cannot establish a spacing intervention, a brain mechanism, real-time performance or applicability to children. First submissions, non-submitters and attrition need separate studies.

## Published evidence, separate from prediction

[Inventory and arm means](evidence.json) checks all 42 remaining definitions against a targeted set of papers. Six definitions have observations, one has a proxy and 35 lack a pair here. This is a partial literature search. Open means no extraction here. Independent verification is pending. Effects below are descriptive percentage-point differences from published means.

* [Roediger & Karpicke 2006](https://doi.org/10.1111/j.1467-9280.2006.01693.x), experiment 2, one-week idea unit accuracy. Three tests after one study period beat one test after three study periods by 5 points (R03, inconclusive, t(58)=1.21). Against four study periods the difference was +21 (R05). These share an arm. At five minutes the latter comparison reversed (71% vs 83%).
* [Kornell et al. 2009](https://doi.org/10.1037/a0015729), experiment 1, fictional questions. Failed pretest then answer vs reading gained 10 points. R06 and R09 use the same observation. Zero initial success includes omissions.
* [Butler 2010](https://doi.org/10.1037/a0019902), experiment 2, repeated identical testing vs passage restudy on novel factual and conceptual inferences (T03), +22 and +17. These endpoints share participants.
* [Butler et al. 2007](https://doi.org/10.1037/1076-898X.13.4.273), experiment 1 conditional analysis after wrong responses, standard feedback across timings vs none +42 (B01, aggregated responses). Immediate minus delayed feedback across types was −5 at one day (p=.34) and −10 in experiment 2 at one week. B02 remains provisional because the final test was cued recall.
* P01 remains open despite [Lindsey et al.](https://doi.org/10.1177/0956797613504302) reporting relative gains. We did not treat those as absolute arm means. M01/M02 require uninterrupted controls. A paused lecture without a test does not qualify.

## Reproduce privately

Use Python 3.12, pandas 2.2.3, numpy 2.3.5, scipy 1.17.0 and scikit-learn 1.8.0 with the pinned IdentityOS checkout from SB03. From the repository root set PYTHONPATH to this root and the SDK root. Obtain the original zip privately from [Kuzilek, Hlosta & Zdrahal, UCI 2015](https://doi.org/10.24432/C5KK69), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filtered, joined and aggregated the records. The initial import failed on '?' before fitting. It is now treated as missing. Two complete runs matched byte for byte here. Compare floats with tolerance across machines.

    OPENBLAS_NUM_THREADS=1 python -m research.sb04.contest /private/data.zip
    python -m research.sb04.screen | cmp - research/sb04/evidence.json

Use private temporary storage for snapshots. Publish aggregates only. Independent reviewers should check the timing assumption, BBB reversal, shared arms and endpoint coding.
