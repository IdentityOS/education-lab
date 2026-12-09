# IEL-005: Knowledge acquisition and feature-ablation investigation
Executed December 9, 2026. Exploratory historical evidence; no independent educational validation.

## Diagnose → research → hypothesis
IEL-004 generated too much cross-learner dispersion and underestimated observed gain. Candidate explanation: endogenous global correctness reinforces generated success/failure. Before implementing, consulted Koedinger et al. (2023), An astonishing regularity in student learning rate, https://doi.org/10.1073/pnas.2221311120; Corbett & Anderson (1994/1995), Knowledge tracing: Modeling the acquisition of procedural knowledge; Knowledge Tracing: A Survey, https://doi.org/10.1145/3569576; Yudelson, Koedinger & Gordon (2013), Individualized Bayesian Knowledge Tracing Models, https://www.cs.cmu.edu/~ggordon/yudelson-koedinger-gordon-individualized-bayesian-knowledge-tracing.pdf; Gong, Beck & Heffernan (2011), How to Construct More Accurate Student Models, https://doi.org/10.3233/JAI-2011-016. Hypotheses: remove one feature at a time to localize model amplification; compare separate prior and transition differences instead of interpreting global history as fixed learner ability. Test observed history prediction separately from free-running historical-schedule simulation.

## Reproduction
ASSISTments 2009–2010 Skill Builder original CSV SHA-256 f22e3fb7872c1784ce93b0f9ebabbe0cbcac4f896fd8b4a11667b9715d77dbdc; 214,425 cleaned original single-skill events. Source: https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010. Credit ASSISTments, Worcester Polytechnic Institute, The ASSISTments Foundation, and Feng, M., Heffernan, N. T., & Koedinger, K. R. (2009), Addressing the assessment challenge in an Intelligent Tutoring System that tutors as it assesses, User Modeling and User-Adapted Interaction 19, 243–266. Terms: https://sites.google.com/site/assistmentsdata/termsofuseforusingdata. Noncommercial only; no raw data, individual rows, fitted parameters or trajectories committed. No E-TRIALS outcomes accessed or scored.
Python 3.13.5, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, scipy 1.17.0, numba 0.65.1. Executed local file Git blob 0984dfad3361809e055552947212917152f3d2bb equals repository source. Execute from checkout:
```sh
python -m pip install numpy==2.3.5 pandas==2.2.3 scikit-learn==1.8.0 scipy==1.17.0 numba==0.65.1
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python research/mechanisms.py /private/skill_builder_data.csv /private/iel005.json
```
Keep output private pending aggregate release review. Reused IEL-004 holdouts: learner split 801 learners, 39,969 events; school split 940 learners, 31,069 events. Training is learner-disjoint within each split, and item difficulty uses training outcomes only for testing. Both holdouts were previously examined. Five paired draw streams (2026–2030) per model and split; 12 model configurations, 120 generated-population simulations; one complete current real-data execution. No claim of a new independent holdout or independent replication. The optimized full and skill-history comparators reproduce IEL-004 rounded aggregate metrics. BKT is pooled across skills, using independent skill states and shared parameters; item-aware models shift guess and mastered-response logits by training-only difficulty. Two fixed equal-weight latent types across skills, with separate initial probabilities and/or transition probabilities. Fit by constrained maximum likelihood, two initializations. PFA-style comparator is a pooled log-success/failure-count logistic model with item difficulty, not exact skill-specific canonical PFA. No forgetting. These are statistical model parameters, not proven mental states or causal effects.

## Results
All figures are rounded. Variation = across-learner correctness SD (percentage points); gain = per-learner average last-three minus first-three accuracy within first six retained same-skill opportunities (pp); loss = prequential log loss. Generated metrics average five seeds. Human reference variation/gain: learner 20.77/8.62; school 18.99/8.08. Conditional on historical observed schedules and selected sequences; this can leak stopping decisions into the schedule without leaking the actual outcome column to the generator.

| Model | Learner loss | Learner variation | Learner gain | School loss | School variation | School gain |
|---|---:|---:|---:|---:|---:|---:|
| Skill history | .54234 | 14.97 | 3.73 | .51883 | 17.96 | 2.34 |
| Full history | .53205 | 22.78 | 3.56 | .52293 | 27.20 | 2.04 |
| Drop global accuracy | .54152 | 15.58 | 3.86 | .52077 | 19.22 | 2.02 |
| Drop global exposure | .53210 | 22.76 | 3.24 | .52389 | 27.31 | 1.54 |
| Drop spacing | .53203 | 22.71 | 3.40 | .52340 | 27.12 | 1.88 |
| Drop interaction | .53207 | 22.79 | 3.54 | .52298 | 27.19 | 2.02 |
| PFA-style | .54742 | 15.25 | 3.63 | .52793 | 18.35 | 3.02 |
| Pooled BKT | .58062 | 14.06 | 2.07 | .55061 | 16.47 | 1.73 |
| Item-aware BKT | .55081 | 13.77 | 1.38 | .53950 | 16.00 | .98 |
| Prior mixture | .54238 | 17.01 | 1.89 | .53856 | 18.45 | 2.01 |
| Rate mixture | .54536 | 13.94 | 4.76 | .53380 | 15.93 | 3.88 |
| Prior+rate mixture | .54187 | 17.26 | 2.14 | .53770 | 18.73 | 2.08 |

## Critique
Global accumulated correctness is the only one-at-a-time deletion that substantially eliminates school overdispersion. It also lowers learner-holdout variation too far and sacrifices learner prediction accuracy, so no universal winner. Correlated features, retraining effects and model selection on reused holdouts mean this is not a causal isolation in humans. Initial-knowledge mixture reproduces more variation than rate mixture in both splits; rate mixture better matches gain but still falls short and performs worse on repeated-error recovery (48.31/50.02% vs human 36.68/35.70%). Skill-history comparator retains strongest school prediction. No BKT variant promoted. All models substantially underestimate human gain; maximum generated gain is 4.76/3.88 pp vs 8.62/8.08 pp. A fixed binary hidden state and pooled learning rates may miss skill-specific mechanisms; current item prior is marginal over exposures; outcome-dependent stopping/schedule selection may bias comparisons. Those are hypotheses, not measured causes.

## Native mechanism integration
Synthetic parameters only. Genuine IdentityOS SDK pinned 91ae328e69b3edf14491ac85c8e3b27ed5fd661f. Native research store has namespace, checksum, parameter binding, revision-checked writes, fork parent provenance and RNG checkpoint. [Verified CI](https://github.com/IdentityOS/education-lab/actions/runs/48365713744): 4/4 tests passed, including analytical BKT update, optimized/reference probability agreement to 1e-12, exact continuation after reopening, branch isolation, stale version rejection, and unmarked store rejection. Same-process reopen, not process-crash or production durability certification. No fitted restricted model loaded into native store; not a production promotion.

## Main issue → literature before next run
All models understate the observed mean improvement. Published research suggests studying mastery attrition and problem-selection bias: Nixon et al., The Complex Dynamics of Aggregate Learning Curves (EDM 2013), https://files.eric.ed.gov/fulltext/ED558215.pdf; Pelánek, Adaptive Learning is Hard: Challenges, Nuances, and Trade-offs in Modeling, https://doi.org/10.1007/s40593-024-00400-6. Also parameter ambiguity/constraints: Parametric Constraints for Bayesian Knowledge Tracing from First Principles, https://www.educationaldatamining.org/edm2024/proceedings/2024.EDM-long-papers.2/index.html; The Misidentified Identifiability Problem of Bayesian Knowledge Tracing, https://eric.ed.gov/?id=ED577166. Next cycle: prespecify policy-aware stopping sensitivity on invented data, compare balanced/available-case/stratified curves and known-policy fixed schedules, then test skill-specific partially pooled initial/transition and performance mechanisms. Separate descriptive conditional fit from causal claims. Use independent external cohort per the new protocol. No synthetic demonstration alone qualifies as validation.
