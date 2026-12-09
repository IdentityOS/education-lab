# IEL-004: Individual human learning dynamics
Executed exploratory historical study, 2026-12-09. No human cognition or causal intervention claims.

## Dataset and reproduction
ASSISTments 2009–2010 Skill Builder, original file SHA-256 f22e3fb7872c1784ce93b0f9ebabbe0cbcac4f896fd8b4a11667b9715d77dbdc. 214,425 original single-skill cleaned interactions. Source: https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010. Credit ASSISTments, Worcester Polytechnic Institute, The ASSISTments Foundation, and Feng, M., Heffernan, N. T., & Koedinger, K. R. (2009), Addressing the assessment challenge in an Intelligent Tutoring System that tutors as it assesses, User Modeling and User-Adapted Interaction 19, 243–266. Terms: https://sites.google.com/site/assistmentsdata/termsofuseforusingdata. Noncommercial only; no educational records, identifiers, fitted coefficients, or individual trajectories committed. Review source terms before further use or release.

Local execution: Python 3.13.5, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0. Source blob 21a9d2368eceaedc1c7aab9b0b82a32e61e0d276 matches executed code. Run from the checkout:
```
python -m pip install numpy==2.3.5 pandas==2.2.3 scikit-learn==1.8.0
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python research/individual_dynamics.py /private/skill_builder_data.csv /private/iel004.json
(cd research && python -m unittest -v test_individual_dynamics)
```
Store results locally, not in Git. A second complete run produced byte-identical aggregate JSON after fixing the insufficient-sample error path. Four local invented-data unit tests passed. CI tests are separate from this restricted-data run.

## Design
Reuse IEL-002 learner (seed 42: train 174,456; test 39,969 rows / 801 learners) and school (seed 71: train 183,356; test 31,069 rows / 940 learners) splits. Learners do not overlap training within each split; school split removes any overlapping learners from training. These are previously examined holdouts, not fresh independent validation sets. Item difficulty is cross-fit by training learner fold and estimated only from training for test items. Unknown items use skill then global priors. Three logistic comparators use exposure (item difficulty and log same-skill count), skill history (plus previous correctness, smoothed same-skill accuracy and error streak), and individual history (plus cross-skill accuracy, cumulative events, intervening event gap and accuracy-by-exposure interaction). No fitted learner ID feature. All state starts empty and resets at each learner.

Prequential next-answer prediction uses observed past responses, never the current response; free-running simulation uses only generated responses and the observed item schedule. Five simulation seeds 2026–2030 per model/split. Schedule may reflect human selection and stopping, and reconstructed exposure is not lifetime practice. Metrics below are descriptive, not causal. Early performance is an observed proxy rather than latent prior knowledge; gain is the last-three minus first-three accuracy in the first six retained opportunities, averaged across each learner's qualifying skills. This is not an estimated individual learning-rate parameter; variation includes Bernoulli noise, item effects and selection. No time-based forgetting, transfer, feedback effect, or specific misconceptions measured. A correct response after two errors is an association, not proof of correction.

## Results
Log loss (lower better), prequential:
| Split | Exposure | Skill history | Individual history |
|---|---:|---:|---:|
| Learner | 0.59025 | 0.54234 | 0.53205 |
| School | 0.59234 | 0.51883 | 0.52293 |

Brier score: learner 0.20175 / 0.18165 / 0.17725; school 0.20236 / 0.17131 / 0.17290 (same order). Free-running metrics below in percentage points except conditional correctness expressed in percent. Generated values are averages across five seeds.

| Split/measure | Human | Exposure | Skill history | Individual history |
|---|---:|---:|---:|---:|
| Learner: accuracy SD (>=10 rows) | 20.77 | 10.39 | 14.97 | 22.78 |
| School: accuracy SD (>=10 rows) | 18.99 | 11.44 | 17.96 | 27.20 |
| Learner: first five correctness SD | 30.15 | 22.27 | 27.93 | 33.34 |
| School: first five correctness SD | 28.00 | 22.94 | 29.20 | 34.86 |
| Learner: mean six-opportunity gain | 8.62 | -0.03 | 3.73 | 3.56 |
| School: mean six-opportunity gain | 8.08 | -0.42 | 2.34 | 2.04 |
| Learner: gain SD | 28.53 | 29.82 | 27.73 | 27.38 |
| School: gain SD | 30.18 | 32.21 | 30.40 | 29.05 |
| Learner: correct after two errors (%) | 36.68 | 61.79 | 39.19 | 35.85 |
| School: correct after two errors (%) | 35.70 | 62.58 | 41.28 | 31.20 |

Coverage learner/school: accuracy SD 553/611 learners; first five 695/816; gain 567/637. Individual-history learner accuracy SD seed range 21.94–23.45 pp (human 20.77), school 26.54–28.02 pp (human 18.99). School skill-history seed range 17.61–18.18 pp. Seed ranges are conditional simulation variability, not human confidence intervals. Individual-history generated school lower-decile accuracy 18.92% versus observed 50.00%; skill-history 45.91%. This is an overdispersion failure, not evidence of a stronger individual cognitive model.

## Interpretation and gates
Skill history materially improves both prediction and several generated-behavior metrics over exposure. Broad history improves learner-split prediction but worsens school-split prediction relative to skill history. It overdisperses generated accuracy, especially on held-out schools. All models understate observed mean gain. Do not promote the broad-history model. The evidence does not identify which individual-history feature is responsible. Next prespecify feature-by-feature ablation, shrinkage and calibrated heterogeneous initial-knowledge/rate mechanisms, evaluate on new authorized data or untouched partitions, with uncertainty and item-matched diagnostics. Test causal effects only with the independent outcome-free trial protocol; no E-TRIALS outcomes accessed or scored.

## Tests and boundaries
Synthetic tests verify lagged features, learner reset, no outcome column needed in generated mode, and insufficient coverage rejection. The first test run exposed an empty gain pivot KeyError; fixed by checking eligible learner count before the pivot. All four tests passed and repeated full-data output was byte-identical. No claim of native IdentityOS state equivalence for these new comparators or upstream TutorGym contribution. IEL-003 strict solve endpoint remains at floor; future intervention work needs a prespecified sensitive endpoint and matched curriculum. No private contributor details in this report.
