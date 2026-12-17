# SB06 | When does a person's confidence help?

[Initial plan](https://github.com/IdentityOS/education-lab/commit/e077d392596cc7e5a248cf3da2bcf62464b8482a) · [Follow-up freeze](https://github.com/IdentityOS/education-lab/commit/d221d1a9ea790ddbb8a718376d3bcb3b040b85d1) · [Initial results](results.json) · [Additional results](extension.json)

Across 14 human datasets we analyzed 3,427 participant records, 880,187 fitting trials and 880,279 held-out trials including 153,251 errors. That is 13.39 times SB05's 256 participant records. Individuals may overlap across experiments. Different outcomes make the Brier scores incomparable to SB05. The work measures correctness after seeing a person's confidence in their answer. It cannot identify the reason for a mistake, infer intelligence from disengagement or establish neural validity.

## Four tasks in the same 181 people

In Mazancieux et al., the estimated probability that someone gave a correct response a higher confidence rating than a wrong response in the same task was 70.83% (approximate 95% interval 69.64 to 72.02%, ties count half). A person can sometimes tell that an answer is doubtful before feedback. This does not establish that they know why.

| Task | Confidence discrimination (AUC) | Task history Brier | With personal confidence bins |
|---|---:|---:|---:|
| Executive function | .810 | .092996 | .086917 |
| Episodic memory | .747 | .158674 | .150740 |
| Semantic memory | .715 | .200974 | .192097 |
| Visual perception | .587 | .221076 | .224059 |

Lower Brier is better. Separating each person's task history from a general profile adjusted for task difficulty changed mean loss by −.000121 (−.000839 to +.000597), inconclusive. Adding confidence reduced it by .004977 (.003909 to .006045) overall but hurt visual perception. Task difficulty and scale use vary. These are average task differences, not proof of stable personal strengths or preferences.

## A more demanding comparison

Personal confidence profiles beat deliberately misassigned profiles in 14/14 panels. But they beat a shared task-and-confidence table in only 4/10 initial panels and 5/14 overall. A wrong identity is a weak control. We therefore tried shrinking personal rates toward that shared table. All ten initial results favored the blend. Those ten informed the choice and are exploratory.

Before scoring four additional panels we locked the blend. For each task and confidence bin, use (personal correct count + 50 × pooled probability) / (personal attempts + 50). The pooled probability uses all fitting participants including the person and 10 pseudo-observations at the task mean. Fifty is a heuristic. It was not optimized.

| Follow-up | Records | Shared Brier | Blend | Paired change and approximate 95% interval |
|---|---:|---:|---:|---|
| Mazor 2 | 143 | .197575 | .195824 | −.001751 [−.003380, −.000121] |
| Mazor 6 | 118 | .201050 | .200148 | −.000902 [−.001821, +.000016] |
| Mazor 7 | 136 | .198460 | .194622 | −.003838 [−.005873, −.001803] |
| Haddara 2 | 75 | .184636 | .175358 | −.009278 [−.012150, −.006406] |

The direction criterion passed. Relative improvements range from 0.45% to 5.02%. Intervals use paired participant means conditional on the fit, without multiplicity correction. New panels share research families. No independent custodian or school validation. The comparison cannot isolate whether the extra signal comes from general ability, calibration or other persistent differences.

## What IdentityOS contributed

The pinned SDK stored one task-by-confidence count table per participant and a conflicting update. Scoring used the restored original summaries. All 3,427 original tables and latest states matched labeled versioned JSON exactly. Application checks caught all 3,427 deliberate whole-record routing mistakes via native envelope identity and via JSON owner labels. Unlabeled payloads lack that check. This is an equal-information tie. The native envelope supplies metadata without an extra owner field in the payload. Handles were retained in memory. No crash, tampering, automatic detection or exclusive predictive advantage claimed.

## Reproduce privately

Source is Rahnev et al., [The Confidence Database](https://pmc.ncbi.nlm.nih.gov/articles/PMC7565481/), [OSF project](https://osf.io/s46pr/), CC0 1.0 per OSF. Keep records private. Download each CSV at https://osf.io/download/ID/ as ID without extension. Hashes in result files. Original studies and OSF identifiers follow in experiment order.

* Mazancieux, Fleming, Souchay & Moulin, retrospective confidence across tasks, s23de.
* Rouault, Seow, Gillan & Fleming (2018), experiments 1 and 2, 5hcuz and 4ybmt.
* Haddara & Rahnev (2022), experiments 1 and 2, ya3k8 and zaxup.
* Mazor, Moran & Fleming, Metacognitive asymmetries in visual perception, experiments 1 through 7, qwa3u, f4q8g, 48qns, wgrys, 9a7mw, em2a6 and mpq2d.
* Zheng, Xue, Shekhar & Rahnev, confidence and expectation, y4a9s.
* Weidemann & Kahana (2016), recognition memory, qvp6y.
* Screened but excluded Xiang et al., u6vbe, continuous estimates without a supplied binary endpoint.

Use the [SB04 environment](../sb04/README.md) with repository and pinned SDK on PYTHONPATH, then run python -m research.sb06.audit PRIVATE_DIR. The audit reproduced both JSON outputs. Numeric task keys are normalized through JSON before comparison.

Use supplied accuracy or stimulus-response equality. Drop absent/out-of-scale ratings, including Zheng cue-only trials and Weidemann ratings outside 1 to 5. Require 40 valid rows per task. Split by file order within participant and task, without assuming chronological order. Use four equal-width scale bins including the top endpoint. The general predictor adds the person's mean to the task mean minus the grand mean, clipped to [0,1]. Task estimates shrink toward general with 20 pseudo-trials. Personal confidence bins shrink toward task with 10. Rotation uses the preceding sorted participant with wraparound. All comparisons weight people equally within panel. AUC omits single-class cells. Trial feedback, stimuli, fatigue, repeated items and order can affect results.

## Next falsification test

Cross interest and incentives within person using matched tasks of calibrated difficulty. Collect prior knowledge, expected success, confidence before feedback, stated effort and optional reasons for skipping separately. Repeat equivalent items under a common incentive with delayed retention. Freeze predictions before independently held outcomes. Test whether stated effort improves prediction over ability and confidence alone. A rebound is compatible with several mechanisms. Leave intent unknown without direct evidence.
