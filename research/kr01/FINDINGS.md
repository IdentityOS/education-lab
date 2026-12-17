# KR01 findings
Frozen source 28e2ab11b66cafa144d9c7abe4f0f9f4ac3a74d0. [CI run 49985733631](https://github.com/IdentityOS/education-lab/actions/runs/49985733631), job 154077239116, two byte-identical runs. [Result artifact](https://github.com/IdentityOS/education-lab/actions/runs/49985733631/artifacts/17085330303), ZIP SHA256 c63e11970d9958dcc006e56f65a4316eb1723e4fb2b5b3ff4e60e1840cc853da. Local execution matches logged counts.
## Six-probe results (% of all 8000 queries per regime)
| Regime | Stale correct | Pooled correct | Recent correct | Switch correct | Revision correct | Revision wrong | Revision abstain |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stable |100|100|99.9125|99.9625|98.70|0|1.30|
| Offset |0|17.0125|99.9125|99.9125|98.70|0|1.30|
| Slope |0|34.55|99.9125|99.9125|98.70|0|1.30|
| Local |37.5|73.65|79.525|79.525|98.75|.0125|1.2375|
| Unmodeled |0|0|.0125|.0125|0|0|100|
| Noisy |100|83.1625|64.0875|64.225|2.5625|.7375|96.70|

All four prespecified gates pass at six probes. This is conditional synthetic feasibility, not broad safety: with two probes wrong rates are 8.975% (unmodeled) and 25.6875% (noisy). At six probes noisy accuracy is just 2.5625%; among 264 answers 59 are wrong (22.35%). Unmodeled has no answered queries. The gate uses wrong per all queries and does not require coverage in those regimes. Do not claim calibrated confidence or successful handling of arbitrary change. Local modeled change improves accuracy over recent linear by 19.225 pp (descriptive paired seed interval 18.466–19.984 pp). Stable, offset and slope each lose 1.2125 pp to recent linear (interval −1.899 to −.526 pp); noisy loses 61.525 pp. Across regimes, no general superiority. The candidate library contains the exact forms of three modeled shifts, so this is an advantage of structural prior, not proof of learning unseen forms. No stronger piecewise regression or noise-adaptive baseline yet. Historical context preservation is a simple in-memory invariant, not durable recovery or knowledge revision under IdentityOS. No human data, no direct comparison to RM01 because regimes, accuracy tolerance, probe information and evaluation grids changed. 24,000 scenario-budget trials use the same 1000 seed IDs repeatedly; 960,000 scored method-query opportunities include abstentions. No independent population inference. Next: noise estimation, coverage constraints in every regime, held-out structural shifts, more realistic baselines and explicit durable versioned context test. No milestone change.
