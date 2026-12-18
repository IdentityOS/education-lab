# SD01 | Can the learner separate spacing from recency?

**16 December 2026 • Exploratory negative result • Synthetic model audit**

The eight-item demo gives the spaced arm a delayed advantage. Moving the massed session from tick 0 to tick 3 removes that average advantage. With shared learning rates the sign reverses for all 256 seeds. The current learner fails the two prespecified tests. Keep the demo for testing experimental infrastructure. Do not use its results to recommend a classroom schedule.

[Decision before simulation](decision.md) · [Complete paired summaries](results.json) · [Analysis](analyze.py) · [Post-run arithmetic check](check.py)

## What changed when we matched timing?

IEL's original demo assigns massed practice at tick 0 and spaced practice at ticks 0, 1, 2, 3. Its "immediate" test occurs at tick 4. The two groups have waited four ticks and one tick respectively. At tick 12 the waits are twelve and nine. We moved the massed session to tick 3, leaving the initial state at tick 0, so baseline mastery also decays before the late massed session. This is a schedule contrast and does not separately identify a pure recency mechanism.

Mean expected spaced minus massed accuracy in percentage points. Each contrast uses the same 256 initial learner states. Both blocks contribute equally.

| Per-item parameters | Massed tick | Target at 4 | Target at 12 | Transfer at 12 |
|---|---:|---:|---:|---:|
| Original | 0 | −2.09 | +5.41 | +5.03 |
| Original | 3 | −16.75 | −0.03 | +4.55 |
| Both massed | 0 | +8.54 | +3.17 | +0.22 |
| Both massed | 3 | −6.13 | −2.27 | −0.27 |
| Both spaced | 0 | +1.40 | +0.76 | −0.12 |
| Both spaced | 3 | −2.04 | −1.11 | −0.01 |

At tick 12 the two aligned default block means were +0.005 and −0.068 pp. Individual differences ranged from −2.18 to +2.01. Under matched massed parameters the range was −2.30 to −2.24 and under matched spaced parameters −1.45 to −0.78. These ranges describe model variation. No humans were sampled. Splitting a session without advancing time made no difference within 1e-10 pp. Parent states remained unchanged.

The mode label changes target gain, durability and transfer gain together. Holding these parameters constant removes the model's mode-specific mechanism. This control tests whether schedule alone creates a benefit. It cannot establish that real spacing has no effect. [Mawson and Kang (2025)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12189222/) found generally positive classroom effects even when restricting their analysis by retention timing.

## Can the same model reproduce a published pattern?

[Rohrer and Taylor (2006)](https://digitalcommons.usf.edu/psy_facpub/1770/) compared five plus five problems a week apart against ten together, and in a separate experiment nine against three together. In both experiments time was measured from final practice. The reference values below are approximate readings from **Figures 1B and 2B** on p. 1215, correcting the abbreviated figure reference in the pre-run record. The nine versus three comparison follows the detailed procedure. Published results were known before simulation. No raw records, refitting, selection of the best clock or formal human statistical test.

| Ticks per week | Spacing week 1 | Spacing week 4 | Extra practice week 1 | Extra practice week 4 | Mean absolute error |
|---|---:|---:|---:|---:|---:|
| Published, approximate | +5 | +32 | +2 | +1 | |
| Zero prediction | 0 | 0 | 0 | 0 | 10.00 |
| 1, primary | −14.31 | −4.65 | +17.50 | +13.46 | 20.98 |
| 2 | −12.76 | +0.97 | +16.06 | +9.29 | 17.79 |
| 4 | −9.92 | +4.25 | +13.46 | +4.21 | 14.34 |
| 8 | −5.44 | +2.63 | +9.29 | +0.77 | 11.83 |

All values in percentage points. Only four dependent contrasts from one paper. The primary prediction missed even the direction at four weeks. The arbitrary clock, generic skill, absent tutorial model and uncertain human means limit interpretation. The benchmark is a stress test, not an estimate of predictive performance across studies.

## After seeing results, can the clock explain the discrepancy?

A loose upper bound follows from the shipped equations. Assume equal initial mastery at the tutorial, ten items in each arm, the original default mode gains and equal delay t after last practice. Let S and M be mastery immediately after the last spaced and massed items. Because waiting only decays mastery and spaced item gain is smaller, S ≤ M and S ≤ 1 − 0.48 × 0.94¹⁰. Durability accumulates per item and does not decay. The post-practice decay rates are therefore a = 0.06667824 and b = 0.11902275 per tick respectively.

The expected difference in points is 78 × (S exp(−at) − M exp(−bt)). Replacing M with S and then S with its upper bound yields an upper envelope maximized at t = log(b/a)/(b−a). The envelope peaks at **12.1583 pp**. This covers every nonnegative common delay, even allowing continuous time. Changing only the tick scale cannot match the published four-week point estimate. The bound does not constrain sampled test scores or establish the true human effect. A separate closed-form calculation checked all 240 block means and extrema to 1e-10 pp using the same initial states.

## Researcher experience and reproduction

The unmodified CLI created, froze, ran, verified, exported and reproduced the reference study. The confirmation job measured +4.92 pp at tick 12 (paired synthetic bootstrap interval +3.83 to +6.02). The model expectation was +5.30. This 160-seed run is separate from the 256-seed diagnostic. Its readable report displays split n/a despite a confirmation job, and labels two distinct protocol hashes. Export preserved a local path in the report. Inspect packages before sharing. The built-in form does not expose the schedule and mode controls needed here. We used the public Python population interface, so the custom analysis does not inherit the GUI's run receipt. Browser usability was not tested.

Reference jobs under study SD01, development 20261216T183855Z-fb5f4a, confirmation 20261216T183901Z-a3d281, matching replay 20261216T183932Z-a96181. All passed lab-verify. Frozen file digest 076cb7f54e84ec5dd2c32e39240b3739bcb574b9174ea0d9fdcf0540a8581533. Use lab-new with plugin abc-practice and default options, then lab-freeze, lab-run for each split, lab-reproduce and lab-verify.

Python 3.12.16, unchanged platform and SDK revisions in decision.md. From the repository root with the pinned IdentityOS checkout at ../idos:

~~~sh
export PYTHONPATH="$PWD:$PWD/../idos"
d=research/spacing-diagnostic
tmp=$(mktemp -d)
python "$d/analyze.py" "$tmp/store" > "$tmp/results.json"
cmp "$d/results.json" "$tmp/results.json"
python "$d/check.py"
~~~

Two independent empty stores on one machine, 18.94 and 18.82 seconds, 132 MiB each. No exclusions or retries. Both results SHA-256 f694b7f5f57af97c66bede5b6ecf21dd3cb0dec70691358bb373dbb76bf5ec9b. The analytical bound and cross-check were added after inspection. The next external test should ask whether a model calibrated without access to final outcomes can predict a delay-by-spacing interaction on unseen materials. Seek independent review of the tutorial alignment, clock mapping and bound before making any predictive claim.
