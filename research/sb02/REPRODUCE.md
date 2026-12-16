# Reproduce SB02 privately

This analysis is for independent noncommercial research. Review [data policy](../../DATA_POLICY.md), [plan](protocol.md), [D2](persistence-plan.md) and [D3](replication-plan.md). The committed files contain aggregate outputs only. Obtain each source directly with permission. Never publish working directories, fitted cells, profiles, learner IDs or source archives.

## Sources and provenance

Accessed 2026-12-16. Source SHA-256 digests are checked by the clients.

- Burr Settles and Brendan Meeder (2016), [A Trainable Spaced Repetition Model for Language Learning](https://aclanthology.org/P16-1174/), [Harvard Dataverse V1](https://doi.org/10.7910/DVN/N8XJME), [file 3091087](https://dataverse.harvard.edu/api/access/datafile/3091087), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Session proportions recomputed, rows filtered by user and time, new noncommercial statistical summaries. No endorsement. SHA-256 26cf9b33f2e9b2e8aa9a8f262a017b30699ca2f625c56a12ce699d4ea7076873.
- Murray et al. (2025), [mathematics spacing and retrieval review](https://aidanhorner.org/papers/Murrayetal_EdPsychReview_2025.pdf), [OSF project](https://osf.io/qtfcu/), [processed archive](https://osf.io/download/ybmjg/). Read only the processed effect CSV in memory. No license grant assumed for redistribution. Use the provider's project metadata and archive digest to resolve transcription ambiguities in the PDF.
- McCurdy, Viechtbauer, Sklenar, Frankenstein and Leshikar (2020), [generation constraint meta-analysis](https://doi.org/10.3758/s13423-020-01762-3). [metadat documentation](https://wviechtb.github.io/metadat/reference/dat.mccurdy2020.html), [pinned source](https://github.com/wviechtb/metadat/tree/143503b13d2310bf323b4f4e75a9bc74c909fc8b) package 1.7-3, GPL >=2. Read data/dat.mccurdy2020.rda. The analytical summaries are new, not replications of the published estimators.

## Execution

Linux, Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, DuckDB 2.0.1, pyreadr 0.5.9, narwhals 2.31.0. Use the SB02 repository root with an unmodified sibling IdentityOS checkout at 9e12b149b76a5c1ee57c694e3d5571194f2c56a6. Set DL, MATHZIP and RDA to absolute paths of the above inputs. Use an isolated local machine with private storage. The hash partition is deterministic pseudonymization, not anonymization.

~~~sh
set -eu
umask 077
export PYTHONPATH="$PWD:$PWD/../idos"
f="$PWD/research/sb02"
tmp=$(mktemp -d)
mkdir "$tmp/p"
(cd "$tmp/p" && python "$f/papers.py" "$MATHZIP" "$RDA" > results)
cmp "$tmp/p/results" "$f/papers.json"
for panel in D D3; do
  suffix=""
  if [ "$panel" = D3 ]; then suffix="_replication"; fi
  mkdir "$tmp/$panel" "$tmp/history$panel"
  (cd "$tmp/$panel" && python "$f/traces.py" "$DL" "$panel" > results)
  (cd "$tmp/history$panel" && python "$f/persistence.py" "$tmp/$panel/analysis.db" "$DL" "$panel" > results)
  cmp "$tmp/$panel/results" "$f/traces$suffix.json"
  cmp "$tmp/history$panel/results" "$f/persistence$suffix.json"
done
~~~

Remove the private work area after review according to applicable retention rules. Run once more from empty directories to test local determinism. The trace outputs round to ten decimal places. Last-bit differences may appear across environments. No source observations are stored in CI.

## Checks and assumptions

- D verifies learner disjointness, time ordering, released proportions versus counts, prediction join cardinality, restored training cell contents and five native history probes. Fractional success is a session-level outcome. Mean squared error is against that fraction, not a binary trial Brier score.
- D2 and D3 freeze profiles at the cutoff, restore them before scoring and verify no earlier same-word overlap or self-donor in evaluated rows. An unseen word refers only to the earlier observation window. The released prior counts can cover a much longer history. Excluding singleton strata and selecting returning users may change the population. Donor assignment uses no outcomes. One cyclic reassignment is a diagnostic, not a randomization distribution. Intervals condition on the fitted predictor and assignment and ignore dependence through shared items, donor links and course structure.
- S validates sign orientation using reported post-test means. The frozen learner is used directly via IdentityOS for schedule execution. Hours-to-ticks rounding, equal item allocations, mean rather than actual intervals, and default mode-specific gains constrain interpretation. No claim of reconstructing complete educational treatments.
- G averages within pair then within article. Multiple generate arms share one control. The article bootstrap resamples articles and excludes all copies of the target when estimating its comparator. Articles can share authors, labs and methods. This is a descriptive out-of-article comparison.
