# SB07 | Let researchers change the question without retraining a language model

[Before-scoring plan](https://github.com/IdentityOS/education-lab/commit/a083c3ee83034d550852f8d68d317e4941d50521) · [All estimates and decisions](results.json) · [Submission analysis](submission.json)

**Decision: retain existing defaults.** This experimental CLI can select a different balance of shared and individual evidence for each researcher-defined group. It runs locally on CPU with no model calls. The six-panel study took about 11 seconds on the first local run, excluding data acquisition and setup. Two runs returned identical result files. This is a convenience measurement, not a speed comparison.

## Try it

Check out this research revision and IdentityOS/IdentityOS at 9e12b149b76a5c1ee57c694e3d5571194f2c56a6. Use Python 3.12 and the [SB04 environment](../sb04/README.md). Run from the education-lab root with the SDK in a sibling folder named idos. Keep CSVs, identifiers, snapshots and predictions private.

    export PYTHONPATH="$PWD:$PWD/../idos"
    umask 077
    D=$(mktemp -d)
    python -m research.sb07.verify
    python -c 'from research.sb07.verify import fixture; print(fixture().to_csv(index=False),end="")' > "$D/example.csv"
    python -m research.sb07.lab run "$D/example.csv" "$D/store" demo research/sb07/config.json > "$D/report.json"
    cat "$D/report.json"
    SID=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["selected"])' "$D/report.json")
    python -m research.sb07.lab predict "$D/example.csv" "$D/store" demo "$SID" > "$D/predictions.csv"

Use the original ID instead of selected to roll back, even after another run under the same name. Save each report. Predict accepts unlabeled data, ignores any outcome column and prints probabilities in input order. The tiny artificial fixture tests plumbing only. Use fresh outcomes for real evaluation.

## Design your own study

Copy [config.json](config.json) and change it outside the repo. One CSV row per observation. Use stable pseudonymous person codes, a task or domain group, a binary 0/1 target and optional categorical columns known at prediction time. Sort rows into the intended order first. At least four rows per person/group and two people overall are required. Inspect derived columns for leakage. The program rejects the target name as a feature but cannot detect a disguised copy. Hold out an entirely new dataset after iterative work.

For example, test voluntary revision by setting target to revised, group to subject and features to difficulty_band and optional_credit. Record every eligible opportunity, distinguish missing observations from a genuine decline and record the decision before revealing feedback. Do not infer motivation from a decline. For confidence itself, change target to high_confidence and remove the reported confidence from the features. Continuous inputs should be binned using boundaries specified before scoring.

| Setting | Researcher control |
|---|---|
| person, group, features, target | CSV column names. Features form joint cells. An empty list is valid. |
| baseline, options | Nonnegative counts of shared pseudo-observations, or pool for entirely shared predictions. |
| prior | Weight of group accuracy in the shared cell estimate. |
| loss | brier or log, with log probabilities clipped to [1e-10, 1−1e-10]. |
| minimum, alpha, margin | Minimum validation participants per group, one-sided error budget per group and required absolute reduction in chosen loss. |

Each run rebuilds from the supplied history. Supply a new complete CSV for another version. The program does not rewrite code, generate new scientific theories, update deployed defaults or accept arbitrary objectives. New learners use shared estimates, unknown cells use group means, unknown groups use the training mean. Each snapshot holds the config, first-half counts, source fingerprint of fit and selection data, SDK version and code digest. The selected snapshot names its parent. Replay requires the same implementation. The checksum detects accidental changes and is not a cryptographic signature. Back up the private store and handles separately.

## How adaptation was tested

Within person and group, the first half fits probabilities, the next quarter selects the lowest average loss across people, and the final quarter evaluates once. File order need not be time order. We froze candidate strengths 0, 5, 20, 200 and pool against 50. The personal probability is (personal hits + strength × shared estimate) / (personal count + strength), falling back to the shared estimate for empty cells. The shared estimate uses 10 pseudo-observations from the group. The automatic selector requires at least 30 people and a paired upper confidence bound below zero after Bonferroni adjustment over alternatives per group. It can still select a harmful change. A regression test reverses held outcomes to demonstrate that failure and verifies recovery. No automatic adoption based on held outcomes.

Across 1,657 participant records there were 766,260 fit, 382,400 selection and 383,952 held-out responses. The three targets reuse these rows. For the primary post-answer correctness task, lower Brier is better.

| Source | Fixed | Selected | Decision |
|---|---:|---:|---|
| Mazancieux four tasks | .153040 | .153040 | Keep all four |
| Haddara 1 | .160118 | .158695 | 20 in both tasks |
| Haddara 2 | .173802 | .173802 | Keep |
| Rouault 1 | .181214 | .181214 | Keep |
| Mazor 3 | .135198 | .134628 | 20, inconclusive |
| Weidemann | .082483 | .082483 | Keep |

Haddara 1 changed by −.001424 (approximate paired 95% interval −.001780 to −.001067). Mazor 3 changed by −.000570 (−.001149 to +.000008). Only one panel cleared the four-of-six requirement toward general use. Unchanged cases are exact ties because predictions were identical. The intervals are conditional on the fit and exclude model-selection uncertainty.

Secondary questions changed the choice. Predicting high confidence without the current rating improved in three panels, including Mazancieux (−.009595) where post-answer correctness retained all defaults. Predicting correctness without current confidence changed two panels. High means at or above the midpoint of the recorded scale. This tests response tendencies, not direct access to knowledge or a brain simulation.

## Participation is a separate endpoint

In 2014J Open University records, 773 of 963 first scores below 40 had a second submission (80.27%). Among 771 graded follow-ups, 94.42% reached 40. For first scores at least 40, 6,521 of 7,592 submitted (85.89%) and 98.25% of 6,513 graded follow-ups reached 40. Denominators are module registrations with a scored first submission. We used the two earliest distinct non-exam due dates per module, lowest ID on ties, excluding banked work. Schedule order can differ from submission order. This is a descriptive comparison across courses. No single dataset here jointly measures knowledge, confidence and voluntary effort. Absence could reflect withdrawal, constraints or missing records.

## Reproduction and attribution

Use [SB06 original study credits and download instructions](../sb06/README.md) for Rahnev et al., Confidence Database, OSF s46pr, CC0, files s23de, ya3k8, zaxup, 5hcuz, 48qns, qvp6y. Same eligibility and scale bins. These data were studied previously and lack independent custody. Place [Kuzilek, Hlosta and Zdrahal, UCI 2015](https://doi.org/10.24432/C5KK69) original zip as data.zip, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), filtered and aggregated here.

    OPENBLAS_NUM_THREADS=1 python -m research.sb07.study PRIVATE_DIR
    python -m research.sb07.submission PRIVATE_DIR/data.zip

IdentityOS provides recoverable, inspectable versions. No unique advantage over versioned conventional storage was tested here. The next external test should freeze the config, have an independent custodian score predictions and collect confidence, optional decisions and later performance on the same participants.
