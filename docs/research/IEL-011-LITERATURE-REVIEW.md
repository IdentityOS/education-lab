# IEL-011 literature review: robust design, valid inference and educational experimentation

Prepared 2026-12-15 for IEL-011. This review was written **before** the IEL-011
confirmation run. It is a targeted methodological review, not a systematic
review and not a novelty search. Every source below was checked against a DOI
resolver, publisher page, arXiv abstract or the primary proceedings page on
2026-12-15. Access level is stated per source; where only an abstract or
metadata was read, no claim is made about results not visible there.

---

## 0. Why this review exists

IEL-010 failed two efficiency gates and showed a 30% confident wrong-sign rate
under structural misspecification, while a model-free audit abstained 97.5% of
the time. The question for IEL-011 is not "which algorithm scores best" but:

> Is there an established method that already solves this problem more reliably
> than a new IEL algorithm, and if not, which established components should be
> combined rather than reinvented?

The short answer from this review is: **the components exist and are mature;
the open problem is the educational decision benchmark and the explicit
safety/efficiency trade-off, not a new estimator.** IEL should adapt and
benchmark, not claim novelty.

---

## 1. Bayesian and robust experimental design

### 1.1 Go & Isaac (2022) — robust expected information gain via ambiguity sets
- **Source:** PMLR 180:728–737, UAI 2022. https://proceedings.mlr.press/v180/go22a.html
- **Access:** abstract and full bibliographic record.
- **Method and assumptions:** replaces EIG maximisation with a minimisation of an
  affine relaxation of EIG over an ambiguity set of priors within a KL ball.
  Shows REIG corresponds to a log-sum-exp stabilisation of sampled EIG.
- **Evidence:** numerical tests with variational nested Monte Carlo, adaptive
  contrastive estimation and MINE; REIG also reduces under-sampled estimator
  variance.
- **Limitations:** the ambiguity set is over the *prior*, not over the
  likelihood family. It does not represent "none of these models is true".
- **Applicability:** directly relevant to IEL-010's finding that design rankings
  are sensitive to priors. It is **not** a fix for structural misspecification.
- **Relation to IEL:** IEL-010 cited it but did not implement it. IEL-011's
  `robust_eig` comparator is a crude ambiguity-set analogue (extreme parameter
  corners with 20% prior mass), not a faithful REIG implementation.

### 1.2 Abdulsamad, Iqbal, Naesseth, Matsubara & Corenflos (2026) — maximin robust BOED
- **Source:** arXiv:2603.14094. https://arxiv.org/abs/2603.14094
- **Access:** abstract/metadata.
- **Method:** maximin robust Bayesian optimal experimental design.
- **Applicability:** the correct formal object for "design against the worst
  case in an ambiguity set". Stronger than IEL-011's corner mixture.
- **Limitation for IEL:** maximin over a set is only as good as the set. If the
  truth is outside the set, the guarantee does not apply.
- **Relation:** extends 1.1; IEL-011 does not implement it and should not claim to.

### 1.3 Catanach & Das (2023) — design metrics under model misspecification
- **Source:** arXiv:2304.07949. https://arxiv.org/abs/2304.07949
- **Access:** abstract/metadata.
- **Method:** analyses how standard optimal-design metrics behave when the model
  is misspecified, and proposes metrics that account for it.
- **Applicability:** the most directly relevant framing for IEL-010's failure:
  it treats misspecification as the object of study rather than an assumption.
- **Relation:** IEL-010 cited it; IEL-011's structural scenarios are an
  application of this viewpoint, not an extension of the theory.

### 1.4 Go, Qian & Yoon (2026) — goal-driven BOED under model uncertainty
- **Source:** arXiv:2605.26093. https://arxiv.org/abs/2605.26093
- **Access:** abstract/metadata.
- **Method:** design selection driven by a downstream decision goal under model
  uncertainty.
- **Applicability:** closest existing formalisation of IEL's "decision-sign"
  objective. IEL-010's decision-sign mutual information is a simplified special
  case; it is not a novel objective.
- **Relation:** duplicates IEL's core idea at a more general level.

### 1.5 Myung & Pitt (2009) — optimal design for model discrimination
- **Source:** *Psychological Review* 116(3):499–518. doi:10.1037/a0016104.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC2743521/
- **Access:** full text.
- **Method:** Bayesian simulation-based design optimisation maximising expected
  model discriminability, with worked retention and categorisation examples.
- **Evidence:** optimal designs materially outperform linear/geometric designs
  for model recovery (e.g. 86.3% vs ~58–62% at N=3; 91.5% vs 65–76% at N=5 in
  their retention example).
- **Limitations:** assumes the candidate set contains the truth; utility is
  model-discrimination, not decision value; optimisation is expensive.
- **Applicability:** establishes that design choice can matter a great deal, and
  that "more data at arbitrary time points" is often worse. It also shows the
  field has treated design optimisation as a mature problem since 2009.
- **Relation:** IEL-010/011 operate in this tradition. No novelty claim is defensible.

### 1.6 Bissiri, Holmes & Walker (2016) — general framework for updating beliefs
- **Source:** *JRSS-B* 78(5):1103–1130. doi:10.1111/rssb.12158.
- **Access:** metadata/abstract.
- **Method:** generalised Bayes updates with a loss- rather than likelihood-based
  update, including tempering of the likelihood.
- **Applicability:** supplies a principled route to deliberately down-weighting a
  misspecified likelihood (tempering) instead of pretending the bank is true.
- **Relation:** IEL-011 considered but did **not** implement tempering; this is a
  documented design choice, not an oversight.

---

## 2. Sequential experimentation under misspecification

- **Catanach & Das (2023)** (above) is the clearest treatment of design metrics
  under misspecification.
- **Myung & Pitt (2009)** shows the value of sequential/adaptive design when the
  candidate set is correct.
- **Gap that remains:** none of the sources read here provides a frequentist
  guarantee for a *decision* when the model class is wrong and the decision
  depends on a delayed outcome that immediate data cannot identify. This is the
  gap IEL-010's certificate exposes. It is a measurement/identifiability gap, not
  primarily an algorithmic one.

**Implication for IEL:** do not search for an estimator that fixes
nonidentification. Either measure the delayed outcome, or state the assumption
that licenses the extrapolation.

---

## 3. Anytime-valid inference, confidence sequences and safe testing

### 3.1 Howard, Ramdas, McAuliffe & Sekhon (2020) — time-uniform Chernoff bounds
- **Source:** *Probability Surveys* 17:257–317. doi:10.1214/18-PS321.
- **Access:** metadata/abstract.
- **Method:** nonnegative supermartingale constructions giving time-uniform
  Chernoff-style bounds and confidence sequences.
- **Applicability:** the correct replacement for fixed-n intervals when data are
  monitored continuously. IEL-010's audit uses a union bound over 32 looks,
  which is valid but loose.
- **Limitation:** requires bounded/sub-Gaussian assumptions and predictable
  sampling; constants are conservative for small n.

### 3.2 Waudby-Smith & Ramdas (2024) — estimating means by betting
- **Source:** *JRSS-B* 86(1):1–27. doi:10.1093/jrsssb/qkad009.
- **Access:** metadata/abstract.
- **Method:** hedged-capital betting confidence sequences for bounded random
  variables; predictable plug-in bets; typically much tighter than Hoeffding.
- **Applicability:** the principled upgrade for IEL's direct-evidence guard.
  At the sample sizes IEL can afford (hundreds), betting sequences are far
  tighter than the Hoeffding radius used in IEL-010.
- **Relation:** IEL-011 does **not** implement it; the guard is a fixed-n
  diagnostic z-test. This is the single largest methodological debt in IEL-011.

### 3.3 Grünwald, de Heide & Koolen (2024) — safe testing
- **Source:** *JRSS-B* 86(5). doi:10.1093/jrsssb/qkae011.
- **Access:** metadata plus published discussion.
- **Method:** e-values and safe tests that remain valid under optional stopping
  and continued sampling.
- **Applicability:** directly relevant to "stop when confident" designs, which
  are exactly what IEL-010/011 use. A posterior-probability stop is not a safe
  test.
- **Limitation:** e-values can be conservative; interpreting them as evidence is
  contested (see the published discussion).

### 3.4 Ramdas, Grünwald, Vovk & Shafer (2023) — game-theoretic statistics
- **Source:** *Statistical Science* 38(4):576–601. doi:10.1214/23-STS894.
- **Access:** abstract/metadata.
- **Method:** unified account of anytime-valid inference via testing-by-betting
  and nonnegative supermartingales.
- **Applicability:** the conceptual frame for IEL's stopping problem.

**Implication for IEL:** IEL-010's stop rule (posterior ≥ .95) has no frequentist
validity under misspecification. Any claim of "confidence" must be tied to a
safe or anytime-valid construction, or explicitly labelled a heuristic.

---

## 4. Adaptive allocation and valid inference

### 4.1 Hadad, Hirshberg, Zhan, Wager & Athey (2021)
- **Source:** *PNAS* 118(15):e2014602118. doi:10.1073/pnas.2014602118.
- **Access:** metadata/abstract.
- **Method:** confidence intervals for policy evaluation that remain valid under
  adaptive experimental assignment, using adaptive weighting / martingale
  arguments.
- **Applicability:** directly addresses IEL-010's worry about selection bias in
  adaptive allocation. The key insight is that adaptivity is not itself a bias
  if the estimator accounts for the assignment mechanism.
- **Limitation:** requires the assignment probabilities to be known and the
  target estimand to be population-level; does not fix model misspecification.

### 4.2 Wager & Athey (2018) — causal forests
- **Source:** *JASA* 113(523):1223–1232. doi:10.1080/01621459.2017.1319839.
- **Access:** metadata/abstract.
- **Method:** model-assisted, asymptotically normal estimation of heterogeneous
  treatment effects.
- **Applicability:** the standard for heterogeneous effects with valid inference.
  IEL-011's heterogeneous-learner scenario is a crude simulation of the problem
  this method addresses properly.
- **Limitation:** needs many units, overlap, and unconfoundedness; not a fix for
  a badly chosen outcome measure.

**Implication for IEL:** "model-independent treatment-effect estimation" is a
solved problem in the sense that valid estimators exist (difference in means,
AIPW, causal forests). IEL should benchmark against these rather than invent a
"direct" estimator. IEL-011's `direct` is the simplest such estimator.

---

## 5. Safe stopping and abstention

- **Grünwald et al. (2024)** and **Ramdas et al. (2023)** provide the formal basis
  for stopping without inflation.
- **Howard et al. (2020)** and **Waudby-Smith & Ramdas (2024)** provide the
  interval constructions.
- **Myung & Pitt (2009)** and **Catanach & Das (2023)** show that design choice,
  not just stopping, drives information.
- **Not reviewed here:** selective classification / reject-option literature
  (e.g. Chow's rule) is relevant to abstention but did not change IEL-011's
  design; this is a gap to close if abstention becomes a primary endpoint.

**Implication:** abstention should be a *decision-theoretic* choice with a
stated cost, not a by-product of a wide interval. IEL-010's audit abstained
because its interval was wide, not because abstention was optimal.

---

## 6. Educational experimentation and heterogeneous learning outcomes

### 6.1 Koedinger, Carvalho, Liu & McLaughlin (2023) — learning-rate regularity
- **Source:** *PNAS* 120(13):e2221311120. doi:10.1073/pnas.2221311120.
- **Access:** metadata/abstract.
- **Claim:** students vary substantially in initial knowledge but much less in
  learning rate, across several datasets and contexts.
- **Applicability:** if learning rate is nearly invariant, then interventions
  that target rate may have small effects, and designs should target initial
  knowledge, retention and transfer instead. This bears directly on which
  decision IEL should be trying to make.
- **Limitation:** observational, model-dependent (additive factors / mixed
  effects), and sensitive to which observations are included (see 6.3).

### 6.2 Simpson, Norberg & Fancsali (2024) — replication
- **Source:** EDM 2024, pp. 420–425. doi:10.5281/zenodo.12729850.
- **Access:** metadata.
- **Claim:** replicates the regularity finding.
- **Applicability:** the finding is not a single-study artefact.

### 6.3 Lee, Lichand, Barnard, Klotz, Thille, Kim & Domingue (2026) — sensitivity
- **Source:** ACM L@S 2026. doi:10.1145/3774398.3811619.
- **Access:** abstract.
- **Claim:** estimates of student-level initial knowledge and rate depend on
  which observations are included; the estimates may not be stable properties of
  learners.
- **Applicability:** a direct caution for IEL's reliance on fitted learner
  parameters and for any claim that a bank of learner models is "the" model.
- **Relation:** **contradicts** a strong reading of 6.1 and is highly relevant to
  IEL-011's structural-misspecification scenarios.

### 6.4 Beauchesne et al. (2026) — personalised AI practice at scale
- **Source:** AIED 2026, LNCS 16581:63–77.
  doi:10.1007/978-3-032-29744-0_5.
- **Access:** abstract, author affiliations, data availability statement.
- **Claim:** in 1.8M (366k post-filtered) interactions from the Campus AI
  platform, initial knowledge varies widely (IQR 2.78–12.18 opportunities to 80%
  mastery) while learning rate is narrow (IQR 7.01–8.25); median 7.22
  opportunities to mastery.
- **Data:** public repository `Campus-edu-AI/learning-rate` with a 49 MB
  `cleaned_df.parquet` (1,796,929 interactions, 12,676 users, 567,012 KCs,
  Mar–Jul 2025), plus code.
- **Applicability:** a real, public, human interaction dataset suitable for
  **retrospective** learning-rate replication. It contains no randomized
  intervention arm, so it cannot identify an instructional effect.
- **Limitations:** observational; single commercial platform; author
  affiliations are the platform (disclosed); no license file was found in the
  repository at review time, so reuse terms are unclear.
- **Relation:** relevant to Phase 5 candidate ranking, not to IEL-011's synthetic
  gates.

### 6.5 E-TRIALS / ASSISTments randomized experiment archive
- **Source:** OSF, doi:10.17605/OSF.IO/59SHV. Public node, created 2021-09-29.
  https://osf.io/59shv/
- **Access:** node metadata, file inventory, `license.txt`, first rows of
  `experiment_descriptions.csv` and `experiment_conditions.csv`.
- **Contents:** `processed_experiment_data.csv` (20 MB),
  `experiment_dataset_2021-09-23.zip` (83 MB), 24+ experiment descriptions and
  condition definitions, problem-type ids, a paper PDF and a dataset description.
- **Evidence that it is genuinely randomized:** `experiment_conditions.csv`
  assigns named arms (e.g. `control`, `treatment1`, `treatment2`, `treatment3`)
  per experiment, and `experiment_descriptions.csv` names an independent
  variable and a posttest dependent variable for each experiment.
- **Licence:** ASSISTments Data Terms of Use (effective 2020-10-30): cite the
  dataset; no commercial use; publish all outcomes openly; no re-identification;
  **no redistribution**; collaborators must obtain the data from the source.
- **Applicability:** the strongest public candidate for evaluation on real
  randomized instructional interventions.
- **Limitations:** outcomes are already public, so a retrospective evaluation is
  contaminated and cannot be called prospective independent validation. Units,
  clustering, and which contrasts map to IEL's binary decision require careful
  reconstruction.

---

## 7. Knowledge tracing and cognitive models

### 7.1 Corbett & Anderson (1994) — Bayesian knowledge tracing
- **Source:** *User Modeling and User-Adapted Interaction* 4:253–278.
  doi:10.1007/BF01099821.
- **Access:** metadata/abstract.
- **Method:** latent binary skill mastery with learn, guess and slip parameters.
- **Applicability:** the structural ancestor of IEL's binary-skill world. IEL's
  `T`, `r`, `s` map onto learn, retention and slip/guess distortions.
- **Limitation:** identifiability problems are well known; the model assumes a
  single skill per item and no forgetting unless added.

### 7.2 Abdelrahman, Wang & Nunes (2023) — knowledge tracing survey
- **Source:** *ACM Computing Surveys* 55(11):224. doi:10.1145/3569576.
- **Access:** metadata/abstract.
- **Applicability:** maps the model families IEL could benchmark against and the
  evaluation pitfalls (leakage, AUC-only reporting, dataset shift).

### 7.3 Khajah, Lindsey & Mozer (2016) — how deep is knowledge tracing?
- **Source:** arXiv:1604.02416.
- **Access:** abstract/metadata.
- **Claim:** simple logistic knowledge-tracing variants can match deep models on
  several benchmarks.
- **Applicability:** a caution against assuming model complexity buys predictive
  or decision value. Consistent with IEL-009/010's negative results.

---

## 8. Apprentice Learner, TutorGym and Model Human Learners

### 8.1 MacLellan, Harpstead, Patel & Koedinger (2016) — Apprentice Learner
- **Source:** EDM 2016. Stable proceedings record via EDM Society.
- **Access:** metadata/abstract.
- **Method:** a computational architecture that learns rules from demonstrations
  and feedback, intended to close the loop between learning theory and
  educational data.
- **Applicability:** an existing, inspectable learner model IEL already integrated
  (IEL D11). IEL's synthetic binary-skill bank is far simpler.

### 8.2 Weitekamp, Siddiqui & MacLellan (2025) — TutorGym
- **Source:** AIED 2025, LNCS. doi:10.1007/978-3-031-98420-4_26.
- **Access:** metadata/abstract.
- **Method:** a testbed for evaluating AI agents as tutors and students.
- **Applicability:** the natural environment for a future IEL benchmark with
  real task structure, rather than an abstract 24-design menu.

### 8.3 Weitekamp, Ye, Rachatasumrit et al. (2020) — differential error types
- **Source:** LNCS. doi:10.1007/978-3-030-52237-7_47.
- **Access:** metadata.
- **Applicability:** directly relevant to whether simulated learners reproduce
  human *error structure*, not just aggregate accuracy — a stronger validation
  target than IEL's current endpoints.

### 8.4 MacLellan (2025) — Model Human Learners
- **Source:** arXiv:2502.02456. https://arxiv.org/abs/2502.02456
- **Access:** abstract.
- **Claim (as stated in the abstract):** a unified computational model of
  learning can predict the outcomes of two human A/B experiments — one on
  problem sequencing, one on item design — and can generate learning curves
  without human data.
- **Applicability:** this is the closest existing method to IEL's stated goal,
  and it reports *human A/B outcome prediction*, which is stronger external
  evidence than IEL currently has.
- **Relation:** **this is the most important comparator IEL has not yet
  benchmarked against.** IEL should not claim that model-guided instructional
  decision-making is novel or unaddressed.

---

## 9. Does an existing method already solve IEL's problem?

| IEL-010 problem | Existing solution | Status for IEL |
|---|---|---|
| Design ranking sensitive to prior | REIG (Go & Isaac), maximin BOED | Adapt/benchmark; do not reinvent |
| Design under model misspecification | Catanach & Das metrics | Adopt framing |
| Decision-focused design | Goal-driven BOED; sign MI | Already established in general form |
| Confident wrong sign under mismatch | No model-free guarantee; requires measurement or assumption | **Open**; guard is a heuristic |
| Wide model-free intervals | Betting CS (WSR), safe tests | Adapt; not yet implemented |
| Valid inference under adaptive allocation | Hadad et al. | Adopt |
| Heterogeneous effects | Causal forests (Wager & Athey) | Adopt |
| Predicting human instructional experiment outcomes | MacLellan (2025) | **Benchmark required** |
| Real randomized education data | E-TRIALS OSF | Evaluate retrospectively |

**Conclusion.** No existing method was found that solves *decision-safe design
under structural nonidentification with immediate-only data*. That is not a
novelty opportunity, but it is not a general impossibility theorem either: the
exact certificate establishes only that the specific immediate-only design pairs
analysed in IEL-010 cannot resolve the retention mechanism without additional or
different measurement. The defensible IEL contribution is a **benchmark and an
explicit accounting of the safety/efficiency trade-off**, not a new estimator.

---

## 10. What IEL-011 adapts, and what it does not

**Adapted:**
- Exact finite-state enumeration and decision-sign design from IEL-010.
- Ambiguity-set idea from Go & Isaac (crude corner mixture).
- Model-free direct estimation and a stopping/abstention rule.
- Structural-misspecification framing from Catanach & Das.

**Not implemented (documented debts):**
- Faithful REIG / maximin BOED.
- Betting confidence sequences or e-values (guard is a fixed-n z-test).
- Causal-forest heterogeneous-effect estimation.
- Model Human Learners as a comparator.
- Clustered/multi-site inference.

**Explicit non-claims:** no novelty, no human validity, no transportability, no
claim that the guard is anytime-valid, no claim that 320 is optimal.

---

## 11. Reference list (verified 2026-12-15)

1. Go, J. & Isaac, T. (2022). Robust expected information gain … ambiguity sets. PMLR 180:728–737. https://proceedings.mlr.press/v180/go22a.html
2. Abdulsamad, H., Iqbal, S., Naesseth, C. A., Matsubara, T. & Corenflos, A. (2026). Maximin Robust Bayesian Experimental Design. arXiv:2603.14094. https://arxiv.org/abs/2603.14094
3. Catanach, T. A. & Das, N. (2023). Metrics for Bayesian Optimal Experiment Design under Model Misspecification. arXiv:2304.07949. https://arxiv.org/abs/2304.07949
4. Go, J., Qian, X. & Yoon, B.-J. (2026). Goal-driven Bayesian Optimal Experimental Design for Robust Decision-Making Under Model Uncertainty. arXiv:2605.26093. https://arxiv.org/abs/2605.26093
5. Myung, J. I. & Pitt, M. A. (2009). Optimal Experimental Design for Model Discrimination. *Psychological Review* 116(3):499–518. doi:10.1037/a0016104
6. Bissiri, P. G., Holmes, C. C. & Walker, S. G. (2016). A General Framework for Updating Belief Distributions. *JRSS-B* 78(5):1103–1130. doi:10.1111/rssb.12158
7. Howard, S. R., Ramdas, A., McAuliffe, J. & Sekhon, J. (2020). Time-uniform Chernoff bounds via nonnegative supermartingales. *Probability Surveys* 17:257–317. doi:10.1214/18-PS321
8. Waudby-Smith, I. & Ramdas, A. (2024). Estimating means of bounded random variables by betting. *JRSS-B* 86(1):1–27. doi:10.1093/jrsssb/qkad009
9. Grünwald, P., de Heide, R. & Koolen, W. M. (2024). Safe testing. *JRSS-B* 86(5). doi:10.1093/jrsssb/qkae011
10. Ramdas, A., Grünwald, P., Vovk, V. & Shafer, G. (2023). Game-Theoretic Statistics and Safe Anytime-Valid Inference. *Statistical Science* 38(4):576–601. doi:10.1214/23-STS894
11. Hadad, V., Hirshberg, D. A., Zhan, R., Wager, S. & Athey, S. (2021). Confidence intervals for policy evaluation in adaptive experiments. *PNAS* 118(15):e2014602118. doi:10.1073/pnas.2014602118
12. Wager, S. & Athey, S. (2018). Estimation and Inference of Heterogeneous Treatment Effects using Random Forests. *JASA* 113(523):1223–1232. doi:10.1080/01621459.2017.1319839
13. Koedinger, K. R., Carvalho, P. F., Liu, R. & McLaughlin, E. A. (2023). An astonishing regularity in student learning rate. *PNAS* 120(13):e2221311120. doi:10.1073/pnas.2221311120
14. Simpson, M. A., Norberg, K. A. & Fancsali, S. E. (2024). Replicating an "Astonishing Regularity in Student Learning Rate". EDM 2024:420–425. doi:10.5281/zenodo.12729850
15. Lee, H., Lichand, G., Barnard, C., Klotz, L., Thille, C., Kim, Y. & Domingue, B. W. (2026). Revisiting the Regularity of Student Learning Rate: Sensitivity to Which Observations Are Included. ACM L@S 2026. doi:10.1145/3774398.3811619
16. Beauchesne, J., Maroti, C., Bratman, J., Pesenti, J., Holt, L., Tambellini, A., McGrath, A., Guo, M. & Peterson, S. (2026). Personalized AI Practice Replicates Learning Rate Regularity at Scale. AIED 2026, LNCS 16581:63–77. doi:10.1007/978-3-032-29744-0_5
17. Corbett, A. T. & Anderson, J. R. (1994). Knowledge tracing: Modeling the acquisition of procedural knowledge. *UMUAI* 4:253–278. doi:10.1007/BF01099821
18. Abdelrahman, G., Wang, Q. & Nunes, B. P. (2023). Knowledge Tracing: A Survey. *ACM Computing Surveys* 55(11):224. doi:10.1145/3569576
19. Khajah, M., Lindsey, R. V. & Mozer, M. C. (2016). How deep is knowledge tracing? arXiv:1604.02416. https://arxiv.org/abs/1604.02416
20. MacLellan, C. J., Harpstead, E., Patel, R. & Koedinger, K. R. (2016). The Apprentice Learner architecture. EDM 2016.
21. Weitekamp, D., Siddiqui, M. N. & MacLellan, C. J. (2025). TutorGym: A Testbed for Evaluating AI Agents as Tutors and Students. AIED 2025, LNCS. doi:10.1007/978-3-031-98420-4_26
22. Weitekamp, D., Ye, Z., Rachatasumrit, N. et al. (2020). Investigating Differential Error Types Between Human and Simulated Learners. LNCS. doi:10.1007/978-3-030-52237-7_47
23. MacLellan, C. J. (2025). Model Human Learners: Computational Models to Guide Instructional Design. arXiv:2502.02456. https://arxiv.org/abs/2502.02456
24. E-TRIALS / ASSISTments. Exploring Common Trends in Online Educational Experiments Data. OSF. doi:10.17605/OSF.IO/59SHV
25. Campus AI. `Campus-edu-AI/learning-rate` public reproduction repository. https://github.com/Campus-edu-AI/learning-rate
26. ASSISTments Data Terms of Use (effective 2020-10-30). https://www.etrialstestbed.org/resources/terms-of-use

### Note on citations already in IEL-010 that were re-verified here
IEL-010 cited arXiv:2304.07949, arXiv:2605.26093, arXiv:2603.14094 and
https://proceedings.mlr.press/v180/go22a.html. All four resolve to real papers
with the titles implied by the IEL-010 text; none was fabricated.
