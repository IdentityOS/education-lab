# SB02 | Does the right learner history improve recall forecasts?

**16 December 2026 • Internal retrospective research • Frozen platform**

Matching an earlier learner profile to the correct person reduced prediction error in two disjoint panels from one public language platform. The improvement was about one percent of mean squared error. The uncalibrated practice simulator performed poorly on this transfer task. Mathematics scheduling results depended on how elapsed time was represented. No intervention recommendation follows.

[Analysis plan](protocol.md) · [Profile extension](persistence-plan.md) · [Second panel decision](replication-plan.md) · [Source and reproduction guide](REPRODUCE.md)

## 1. Distinguish prior word performance from learner history

We checked all 12,854,226 released Duolingo session-word observations from 115,222 anonymized users. All met the stated eligibility checks. We used training records from earlier times and different users, then scored 3,206,470 later observations across 37,422 unique test users. The training sets overlap. Panel B users contributed earlier observations to A's fit. Panel B was refit excluding both evaluation panels. Its later responses were unscored at the replication decision. Both panels belong to the same dataset. Counts across analyses below overlap.

| Session forecast | Panel A, 18,716 learners | Panel B, 18,706 learners |
|---|---:|---:|
| Global training mean | .058152 | .058283 |
| Language and exposure count | .058117 | .058244 |
| Also elapsed time | .057966 | .058066 |
| Instead add earlier correct count | .057611 | .057744 |
| Both history and elapsed time | .057598 | .057757 |
| Frozen practice mapping, no waiting | .128894 | .128689 |
| Frozen practice mapping with waiting | .302623 | .302237 |

Lower is better. The outcome is fraction correct in the current session. We averaged squared error within each learner, then averaged learners equally. The first five predictors are descriptive statistical baselines fitted for this evaluation. They are separate from the unchanged IEL model.

Adding correct counts to exposure and elapsed time reduced error by 0.635% and 0.531%. Paired differences and 95% intervals were −.000368 [−.000419, −.000317] and −.000309 [−.000355, −.000262]. Both fall below the 1% practical reference. Adding elapsed time after success history produced small changes of opposite signs with intervals spanning zero. The latter comparison also changes the smoothing hierarchy. Selected review timing, unobserved practice and coarse bins preclude causal interpretation.

The frozen model maps every earlier exposure to a single massed block followed by the last gap. This severe simplification omits the actual practice sequence. Mean predicted recall with waiting fell about 33.5 percentage points below observed recall in each panel. Even without waiting, the shortfall exceeded 18 points. Its 90% response ceiling lies just above the observed overall mean. Check calibration, domain mismatch and time representation before attributing the result to any single component.

[Panel A results](traces.json) · [Panel B results](traces_replication.json)

## 2. Is it useful to remember which learner generated the history?

For each returning learner and language we calculated the earlier difference between actual and forecast recall, shrank that estimate, and stored it through native IdentityOS snapshots. After recovery we applied the same fixed adjustment rule to other words. No evaluation word appeared in that learner's earlier window. Older history from before the archive window could still exist. We compared a correctly matched profile with no adjustment and with another learner's adjustment from the same language and activity band.

| Paired evaluation | Panel A, exploratory | Panel B, replication |
|---|---:|---:|
| Later rows with a same-language earlier profile | 992,888 | 1,008,150 |
| After removing previously observed words | 593,556 | 595,814 |
| After requiring a different donor | 591,236 | 595,109 |
| Unique evaluated learners | 7,548 | 7,566 |
| No profile, MSE | .063732 | .064423 |
| Reassigned profile, MSE | .064051 | .064740 |
| Correct profile, MSE | .063190 | .063618 |
| Relative improvement over no profile | 0.85% | 1.25% |
| Relative improvement over reassignment | 1.35% | 1.73% |
| Learners improved versus no profile | 58.5% | 58.1% |
| Row MAE, no profile to correct | .16940 to .16816 | .17062 to .16954 |

Both prespecified comparisons cleared the interval rule. Paired learner-level changes in MSE with marginal 97.5% intervals:

| Correct minus comparator | Panel A | Panel B |
|---|---:|---:|
| No profile | −.000542 [−.000673, −.000411] | −.000805 [−.000980, −.000630] |
| Reassigned | −.000862 [−.001013, −.000711] | −.001122 [−.001327, −.000916] |

All six language point estimates favored the correct profile over none in both panels. These slices share users and are exploratory. The result concerns 1,186,345 observations for 15,114 returning learners. Reassignment is a single negative control. It slightly worsened MSE compared with no profile. Shared words, courses, profile donors and training data can induce dependence outside learner clusters. Intervals are conditional approximations.

**Interpretation.** Earlier cross-word performance carries modest information. It could reflect prior skill, device, curriculum selection, review habits or context. A single shrunken residual is sufficient for this finding. SB01 compared quiz timing in a synthetic model at equal budgets. SB02 supplies extra information from other words, a different question. IdentityOS reliably restored the information. Equivalent storage with the same records should give the same prediction. No exclusive runtime advantage, learning gain or benefit of storing a complete personal history was tested.

[Profile results A](persistence.json) · [Profile results B](persistence_replication.json)

## 3. Does the spacing issue recur outside the pilot?

The mathematics archive contains 69 effects across 31 study IDs. Of these, 26 cumulative and 20 retrieval effects are outside the direct schedule analysis. Of 23 intersession effects, six lacked a usable exposure and control schedule, and three were from previously inspected pilot studies. The primary comparison therefore contains **14 contrasts, five study IDs and four first-author labels**. Study IDs can share researchers. Signs of reported effects are uncertain, even when nonzero.

| Sign forecast | Correct /14 | Mean accuracy across studies |
|---|---:|---:|
| Always favor spacing | 11 | 70% |
| Default learner, one tick per day | 9 | 70% |
| Same massed gains in both arms, daily | 3 | 30% |
| Default, one tick per week | 3 | 30% |
| Default, two ticks per day | 7 | 45% |

Under the primary clock and equal final delays the default was right on 9/11 compared with 8/11 for always positive. It missed all three unequal-delay contrasts, which came from a single study. No advantage is established. The default is capable of correct forecasts under some schedules. The result changes sharply with the clock, and the mode label changes the assumed gain. The analytical limitation in SD01 applies to its specified design. This comparison cannot isolate a universal defect in forgetting.

## 4. What happens when an intervention cannot be represented?

The generation-effect archive provided 1,653 condition rows in 804 read-versus-generate pairings across 126 articles. All pairings were usable. Article-averaged generation benefits were positive in 116 articles. The equally weighted difference was +11.60 percentage points (article bootstrap 95% interval +9.85 to +13.28). Item memory averaged +13.60 points across 123 articles and context outcomes +5.65 across 43, with overlapping articles. Nine mixed pairings are included in the overall result only for the main comparison. This descriptive aggregation does not reproduce the original meta-analytic model.

The frozen practice learner has no distinct read versus generate action. Encoding identical events would imply a zero difference. That hypothetical baseline missed article means by 12.62 points on average. Predicting the mean of other articles reduced error to 7.39 points, with a paired bootstrap change interval of −6.52 to −3.94 points. This quantifies a representation gap. It is not a native prediction score.

[Full mathematics and generation aggregates](papers.json)

## Research decision

Keep the implementation frozen. Strongest observed signal: modest predictive value of a correctly attached prior profile within one platform. Recurring limitations: time-unit sensitivity, weak out-of-domain calibration and missing intervention distinctions. No readiness promotion, external validation claim or recommendation to change practice schedules.

Next decisive evidence would come from another platform with chronological histories, a comparison to equal-information portable state, and independently held experiments with timing and exposures known before outcome access. Report error by learner and item, conditional on review selection. Count research groups by verified authorship and collaboration, never from row counts.

## Audit trail

- Base 206cc29ffed41e9ca09f598060fc3e5abaec1574. Workbench tree 1851d093b6e046d0abae1bf0bdb14f61618345c1 unchanged. Native pin 9e12b149b76a5c1ee57c694e3d5571194f2c56a6.
- [Main plan](https://github.com/IdentityOS/education-lab/commit/1c4efd3c8cc6dab94579e0a9243c29d7128ec340), [profile plan](https://github.com/IdentityOS/education-lab/commit/7cc00c7aeb71aa284f9efabfb9c0e771f99c6240), [second-panel plan](https://github.com/IdentityOS/education-lab/commit/fa61b36491d38d5dcadee992023afdc82f172ebb). Git timestamps give internal provenance only.
- Every aggregate result file matched a second run byte for byte on this host. Native snapshots round-tripped. The initial panel-parameterized profile client failed on Python string formatting of a SQL schema before loading the profile data. Escaped the literal braces and reran from empty stores. Original panel results also matched. No model or outcome-dependent parameter changes.
- Approximate per-run wall times on this host: papers 39 seconds, trace replay 16 seconds, profile replication 14 seconds. Private working files roughly 614 MiB per full first-panel and paper pass, excluding source archives. Data acquisition and package setup extra. Synthetic checks, local repetition and code review cannot replace independent replication.
