# Paired prediction studies with IdentityOS

This workflow accepts new tasks and probability forecasts from any model or human forecaster. It evaluates the direction of an A minus B difference in accuracy, in percentage points. It requires IdentityOS for snapshot creation and recovery. The original standalone scorer remains available for independent audit. Historical experiments retain their original execution paths.

## Rehearse with four public synthetic tasks

Use Python 3.12 in an isolated environment. Run from the education-lab root. Keep the study store outside git. The snapshot uses the IdentityOS persistence layer directly, with no agent, browser, production profile or model calls.

~~~sh
git clone https://github.com/IdentityOS/IdentityOS.git ../iel-sdk
git -C ../iel-sdk checkout --detach 9e12b149b76a5c1ee57c694e3d5571194f2c56a6
export PYTHONPATH="$PWD/../iel-sdk"
python -m pip install 'jsonschema>=4.18,<5' numpy scipy
d=validation_package/example_synthetic
tmp=$(mktemp -d)
receipt=$(python -m workbench.study freeze --store "$tmp/study" \
  --tasks "$d/task.json" --candidate "$d/predictions.json" \
  --baseline "$d/baseline.json" --protocol "$d/protocol.md" --threshold 2)
echo "$receipt"
python -m workbench.study score --store "$tmp/study" --receipt "$receipt" \
  --outcomes "$d/outcomes.json" > "$tmp/private-score.json"
python -m unittest discover -s tests -p test_evidence.py -v
~~~

Expect four tasks and a candidate minus uniform baseline mean Brier difference near -0.177917. This is a plumbing check with invented answers. For each task, sum the squared differences between the three probabilities and the truth indicators. Average over every task, including abstentions. Negative differences favor the candidate. Tasks can be correlated. This descriptive comparison provides no confidence bound or evidence of generalization.

## Run a new study

1. A custodian defines the blinded task list, target population, A and B orientation, outcome timing and threshold. Use the example JSON shapes. Agree in writing on inclusion, grouping, missing outcomes, exposure history, model versions, strong baselines and what result would refute the hypothesis. Store that agreement in the protocol. Only aggregate tasks belong here. Review free text manually for leakage.
2. The predictor supplies one categorical decision and three explicit probabilities per task for each method. Use a fresh directory. Freeze before outcome access. A single stored snapshot binds both methods, protocol, tasks, scorer and schemas. Preserve the exact code revision and SDK pin separately.
3. The custodian records the receipt and timestamp outside the predictor's control before unblinding. Record all submissions and withdrawals. Transfer only the dedicated study folder through an approved channel. Use a trusted checkout of the same revision to score locally with that original receipt. Treat the detailed output as private because it contains task-level results.
4. Verify the outcome digest against the custodian's independently retained input, check the standalone scorer, and review every exclusion before sharing approved aggregates. The threshold is inclusive on both material boundaries. The software cannot prove timing, randomization, consent, blinding, baseline quality or completeness of the submission history. It cannot detect an invented outcome file supplied by a custodian.

## Audit of existing reproduction paths

- IEL-009 previously compared only gates. Now both frozen predictions and scores must match the checked-in references, with environment metadata excluded, both prediction hashes checked separately, and numeric values compared with an absolute tolerance of `1e-6`. The archived run used numpy 2.3.5/scipy 1.17.0; a run on numpy 2.5.5/scipy 1.18.1 showed maximum absolute drift 1.61e-7 in fitted parameters and 5.07e-8 in scored contrasts, while all gates and both self-hashes matched. Larger differences fail; investigate any future failure before changing the tolerance.
- IEL-010 ignored a failed test command. It now stops immediately, checks published verdicts and runs discovery and confirmation again in a clean directory. Repeat equality on one host cannot establish cross-platform agreement.
- IEL-011 already compared scientific content. Local replay reproduced the accuracy pass, safety failure and efficiency failure. These failures remain research findings.
- Fixed protocols reject conflicting configurations. The workbench seed is a configuration default. The underlying frozen scripts determine actual seeds.
- New runs hash the report before writing the manifest. Save the printed manifest SHA-256 separately. Run `python -m workbench verify --run DIRECTORY --sha256 SAVED_DIGEST` on the original directory. This checks listed files and configuration consistency. Additional files are outside the receipt. Compact exports omit working files and cannot replace an original run. Export refuses existing destinations and older runs without a hashed report. Review all logs and paths before sharing.
- The [aggregate audit](BENCHMARK-AUDIT-2026-12-16.md) remains exploratory. Recomputing the paired sign-flip diagnostic gives p=0.0625. No new participant records or externally held results were used.

## Release decision

Suitable for a supervised synthetic rehearsal and methodological review. Independent human validation, transport to a new setting, organizational access controls, and a shared institutional deployment remain unverified. A separate replication team should record its own environment, hashes, disagreements and interpretation before any change in readiness.

## Paired accuracy and optional inference

The primary descriptive statistic is candidate minus baseline three-class accuracy over all tasks. Abstentions count as errors. Wrong sign means an explicit opposite prediction on a material effect. Null predictions count as decisions. Empty denominators return null. Brier is secondary.

Only add `--independent-experiments` at freeze when a custodian has established one independently sampled task per experiment and the analysis plan justifies independent, identically distributed pairs. This declaration is stored in the receipt. It enables two-sided exact McNemar inference conditional on discordant counts, a 20,000-draw percentile bootstrap over paired differences and exact binomial intervals for wrong signs among material tasks. No discordance yields p=1. Constant paired differences yield no bootstrap interval. Small or unrepresentative samples can make intervals misleading. These are marginal intervals with no multiplicity correction. Do not enable this for repeated contrasts, clustered experiments or the synthetic rehearsal. No result automatically authorizes use.
