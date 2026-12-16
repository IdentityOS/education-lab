# SB03 | Separate learner actions from memory forecasts

**16 December 2026 · Research preview · No change to the frozen learner**

[Initial plan](PLAN.md) · [Action register](actions.psv) · [Memory results](specialist.json) · [Follow-up decision](followup.md) · [Action results](retrieval.json)

## What the extension does

The external IEL plugin records distinct experimental actions, checks arm direction and endpoint units, saves the protocol and aggregate evidence through native IdentityOS snapshots, restores the records and compares observed outcomes. It covers all 45 previously unsupported SB01 questions as measurement designs. Only R01, R02 and the R04 classroom proxy have matching data in this run. For the other 42 the report shows missing evidence. It does not infer mental states from labels. None of the 45 becomes a validated brain simulation. The original SB01 capability assessment remains unchanged.

The register distinguishes reading, retrieval, correction, explanation, hinting, rehearsal, guidance, fatigue and other constructs. Each row defines two operational conditions. Case-specific strata support comparisons such as low versus high experience. A study must substantiate the measurement, assignment, time window, scale and matching assumptions. For example, a missing click alone cannot identify a lapse of attention. Multiple measures and independent human evaluation would be required to support a biological interpretation.

## Specialist memory forecast

We used [FSRS](https://github.com/open-spaced-repetition/py-fsrs) 6.3.4 without tuning and the frozen practice equations, with the same one-exposure history. Data are the noncommercial [Duolingo replication archive](https://doi.org/10.7910/DVN/N8XJME) of [Settles and Meeder](https://aclanthology.org/P16-1174/), CC BY-NC 4.0. See [SB02 sources](../sb02/REPRODUCE.md). The SB02 test population was previously scored. This is a retrospective subset, not a fresh validation. The public Anki benchmark required authorization and was not used.

| Forecast | Learner-weighted MSE | Mean absolute error by row | Mean bias by row |
|---|---:|---:|---:|
| Frozen IEL practice mapping | .41861 | .61095 | −.55914 |
| FSRS default | .09290 | .19227 | −.01996 |
| Earlier training mean | .07509 | .18222 | −.00044 |
| Language, previous success and elapsed-time bin | .07484 | .18161 | −.00111 |

206,574 earlier training rows, 70,949 later test rows from 9,741 disjoint test learners. Outcome is fraction correct in a session for one word. The FSRS minus IEL paired user error difference was −.32570 (95% interval −.33032 to −.32109). Against the empirical comparator the difference was +.01806 (+.01682 to +.01931). FSRS improved on the original proxy at both delays, but failed to beat even the overall mean. The simplest interpretation is poor calibration of the frozen proxy. This comparison cannot establish a globally better provider.

Both providers received the same two possible one-exposure records. FSRS interprets success as Good and failure as Again. IEL ignores prior correctness and starts at the mean of 128 native initial states. Elapsed days are rounded to the nearest day, including zero. Defaults, rating assumptions and platform selection matter. The empirical comparator uses the same training users as the training mean, with 50 pseudo-observations per cell. Existing language and time bins can encode platform effects. Intervals condition on the training sample and do not cluster shared words.

The native snapshot replay preserved each exposure record and reproduced both forecasts over all 350 observed rounded delays. This tests switching between two numerical scorers with an explicit event representation. It does not migrate a complete agent, model parameters or hidden state, and no hosted LLM was used. No claim of lossless arbitrary provider switching.

## Testing versus restudy

[Murray et al. (2025)](https://aidanhorner.org/papers/Murrayetal_EdPsychReview_2025.pdf), [OSF archive](https://osf.io/qtfcu/), previously excluded retrieval rows. All 20 contrasts across six study IDs were retained in the descriptive analysis. Twelve were positive. Only one of seven short-delay effects was positive, versus seven of nine longer-delay effects. Four lacked delay classification. Feedback groups each contained six positive effects out of ten, with different study composition. No causal comparison of feedback policies is justified.

| Matched action contrast | Study IDs | Contrasts | Equal-study mean difference |
|---|---:|---:|---:|
| R01, short-answer retrieval minus restudy, one week | 3 | 6 | +17.08 pp |
| R02, same direction, five minutes | 1 | 3 | −13.32 pp |
| R04, classroom subset, quiz proxy | 2 | 2 | +15.11 pp |

These overlap, totaling ten distinct contrasts. Means are descriptive arithmetic on published results, without adjustment for study precision or shared arms. One study supplies all five-minute comparisons. Do not infer a causal crossover or generalize across content. No fitting to these three endpoint summaries.

**Exploratory prediction.** After noticing the timing difference, we held out one study ID at a time among 16 delay-coded contrasts in four studies. Predicting the mean standardized effect within delay category instead of the overall training mean reduced equally weighted study MAE from .584 to .437. Sign agreement went from 8/16 to 13/16 by row. This is a candidate for an independent test. Design after outcome inspection and few studies preclude a confirmatory claim.

## Reproduction

Use Python 3.12.16, fsrs 6.3.4, DuckDB 2.0.1, NumPy 2.3.5 and pandas 2.2.3. Obtain authorized copies of the two sources following [SB02](../sb02/REPRODUCE.md), set DL and MATHZIP to absolute paths, and place the clean pinned IdentityOS checkout alongside IEL. Use a private working directory and approved aggregate inputs only. The protocol, local reports and exports can retain input values. Do not publish those files.

~~~sh
set -eu
umask 077
export PYTHONPATH="$PWD:$PWD/../idos"
f="$PWD/research/sb03"
export IEL_PLUGIN_PATH="$f/actions.py"
t=$(mktemp -d)
python -m unittest discover -s research/sb03 -v
(cd "$t" && python "$f/specialist.py" "$DL" "$MATHZIP" > specialist.json)
cmp "$t/specialist.json" "$f/specialist.json"
python "$f/retrieval.py" "$MATHZIP" "$t/options" > "$t/retrieval.json"
cmp "$t/retrieval.json" "$f/retrieval.json"
python -m workbench lab-new --home "$t/run" --plugin action-evidence --study-id SB03 --title "Timing and recall" --options "$(cat "$t/options")" --experiment-id sb03
python -m workbench lab-freeze --home "$t/run" --experiment sb03
python -m workbench lab-run --home "$t/run" --experiment sb03 --split development > "$t/job.json"
job=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$t/job.json")
python -m workbench lab-verify --home "$t/run" --job "$job"
python -m workbench lab-reproduce --home "$t/run" --job "$job"
~~~

For a new study, pass an options object like the one below. Replace the illustrative values with comparable, approved aggregate estimates. Use the exact action labels, context and measure in the register. Proportions range from zero to one. Each study receives equal weight after averaging its contrasts. Keep development and confirmation study IDs separate. This aggregate input workflow cannot prove a prospective freeze. Raw individual data and identity attributes do not belong in it.

~~~json
{"source":"Illustrative arithmetic only","development":[{"case":"R01","study":"illustration","contrast":"1","context":"week","measure":"accuracy","a":{"action":"retrieve.short_answer","mean":0.6},"b":{"action":"study.restudy","mean":0.5}}]}
~~~

## Integrity and remaining limits

Both specialist runs and both aggregate extractions matched byte for byte. The first specialist attempt failed on a reserved SQL alias before scoring. Renaming it resolved the parser error. A nested-directory test exposed a path bug in the frozen native checker. It can read an unrelated Git revision. Run from the repository root. The extension separately verifies the imported persistence source, revision and clean runtime directory. Two fresh specialist runs after that check matched the earlier outputs. Four contract tests exercised all registered contexts, including rejection and missing outcomes. Development job 20261216T193046Z-4fbbf9 and replay 20261216T193048Z-643f7d both verified and matched.

Do not promote a provider on these results. The next useful evidence is a blinded comparison using authentic previous ratings, response times, multiple sessions and a second platform. Keep the remaining 42 evidence gaps visible.
