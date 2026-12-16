# Independent researcher evaluation: proposed v1.1 handoff (2026-12-16)

**Status: prepared for external review, not accepted, preregistered or executed.** No external evaluator/custodian or data permission has been secured. This is a prospective proposal informed by the existing class-A benchmark audit, not a retrospective revision to the frozen v1.0 protocol. No new synthetic experiment or model claim.

## Track A — independent software reproduction (no human data)

Offer an external researcher a small useful contribution: a reproducible record of when a simulated decision method fails, plus an adapter interface they can extend to their own research. Ask for one independent reproduction and a specific criticism, not endorsement.

Use pinned integrated revision `ceaccc69c60b16430aa1782a6a273a61a72914e7` (research preview; check actual release tag availability). On a clean machine:

```sh
git clone https://github.com/IdentityOS/education-lab.git
cd education-lab
git switch --detach ceaccc69c60b16430aa1782a6a273a61a72914e7
python -m venv .venv
. .venv/bin/activate
python -m pip install -r workbench/requirements-optional.txt
python -m unittest discover -s tests -v
python -m workbench doctor
python -m workbench reproduce --experiment IEL-009 --out /tmp/external-iel009
python -m workbench reproduce --experiment IEL-011 --out /tmp/external-iel011
python -m workbench export --run /tmp/external-iel011
```

Expected: IEL-009 archived six-gate agreement; IEL-011 G1/G4/G5 pass, G2 safety fails (11.76% wrong confident), G3 efficiency fails/undefined. Do not require a positive scientific result. Reviewer records commit, environment, commands, run manifests, hashes, gate agreement, wall-clock time, manual steps, problems and independent verdict. If an environment cannot execute, report blocker rather than substitute results. Researcher retains authorship and controls what may be published. A maintainer/agent rerun is not external reproduction. Completion: a named consenting external researcher independently returns verifiable artifacts.

## Track B — externally controlled human evidence

**Question:** Given two fully specified instructional conditions, can a frozen decision procedure anticipate the direction and practical importance of the difference on a common delayed learning assessment, better than simple prespecified baselines, without human outcomes from those experiments?

Use a single contrast per independent randomized experiment for the primary analysis. Proposed initial task family: additional practice with immediate feedback versus a shorter amount of practice on the same mathematical skill; both arms assessed with the same held-out delayed posttest, defined before results. This is an example for discussion, not a claim that such a dataset exists. Candidate scope may change before protocol approval if the partner has a more useful contrast. Match assessment, timing, population and task semantics across methods. No child-contact or classroom intervention is authorized.

The custodian supplies opaque task IDs, intervention and control descriptions (A/B direction explicitly fixed), curriculum and task examples, population at permitted aggregate level, randomization unit, planned sample size if actually available pre-outcome, primary endpoint, timing, outcome units, and known pre-intervention constraints. No observed sample sizes, completion rates, standard errors, effect summaries, outcome-derived metadata, identifiable records, source titles or URLs are exposed to predictors. The custodian checks duplicates, arm membership, assignment integrity, missingness/attrition, outcome normalization, estimand, and eligibility before unblinding predictions. Use ITT where identifiable; otherwise label the estimand and sensitivity limits. If randomization is clustered, use the appropriate cluster-level analysis of human outcomes. Exclude ambiguous orientations prospectively with reason. Keep a complete eligibility log. Hash a salted outcome commitment for existing nonpublic outcomes; for prospective not-yet-existing outcomes commit the analysis specification and later hash observed outcomes before scoring. Record dates via independent receipts.

### Comparators and methods

- Constant no-material-effect; uniform probability baseline for Brier; majority class learned exclusively from a distinct, approved training source (never from the evaluation tasks); always-positive/negative diagnostics declared in advance.
- A deterministic intensity heuristic, specified before outcomes: predict positive when A has more practice, negative when B has more practice, otherwise abstain. If all tasks have the same direction by construction, acknowledge this and choose a harder varied task set or restrict the claim.
- A simple statistical comparator trained only on preauthorized training data, with features that exist at decision time. No outcome-dependent interval widths.
- Model Human Learners or TutorGym/Apprentice Learner only if their authors agree on comparable tasks and a real available implementation executes. No substitute or forced comparison. pyBKT integration does not constitute an intervention-effect predictor. IEL-011 is a design selector, not a metadata predictor; do not label its existing output an eligible prediction method. Specify and test an actual candidate mapping before enrolling evaluation tasks; if no mapping exists, this track is blocked.

### Preregistered analysis proposal (to be agreed before outcomes)

Primary: paired difference in three-class accuracy (positive, negative, no material difference), abstentions counted as errors, candidate versus a named primary baseline frozen before evaluation. Use one independent experiment per task or a prespecified clustered resampling/permutation analysis if multiple contrasts are necessary. Report paired uncertainty and test assumptions; do not compare a Wilson bound with a baseline point estimate. For a binary paired correctness comparison on independent experiments, use exact McNemar test and paired bootstrap confidence interval, reporting discordant counts. If clusters are not independent or exchangeability is unjustified, report descriptively or use a partner-approved design. No claims from a post-hoc selected baseline. Success proposal: positive paired improvement with two-sided 95% interval excluding zero, at least 75% overall accuracy, and wrong-sign decision rate at most 10% among material tasks. These thresholds are proposals, not validated operating criteria; the custodian/researcher must approve rationale and sample plan before release. Report uncertainty for safety, not a claim of classroom safety.

Secondary: material sign accuracy with positive/negative counts and balanced accuracy, abstention and wrong-sign rates (unconditional and decided-only denominators), null accuracy, Brier, MAE when methods predict a common numeric scale, interval coverage only for comparable defined intervals, and sensitivity to a prospectively approved materiality range. Classify noisy observed effects as estimates, not certain truth; report outcome uncertainty and an independently agreed indeterminate category/sensitivity analysis. Never treat a confidence interval including zero as proof of equivalence. Keep all exclusions, results and deviations.

Materiality: do not reuse 0.02 normalized E-TRIALS units as 2 percentage points. Agree on a minimally meaningful difference on the selected delayed posttest scale, with domain rationale. Freeze the threshold and handling of uncertain outcomes before predictions. The existing scorer labels point estimates; it is plumbing, not a full confirmatory analysis. Validate input schemas, reject extra IDs/duplicates/malformed values and check frozen commitments outside it. Extend scorer or use a separate independently reviewed analysis script to implement paired inference, uncertainty, and safety denominators before real scoring; do not silently change the original scorer.

Sample size: aim for at least 40 independent experiments only as a feasibility planning target, not a power guarantee. Determine actual N from the minimum practically important paired improvement, expected discordance, class mix, clustering, error rate and desired power, using training-only/independent planning data before evaluation. A small feasibility set (e.g., 5 independent tasks) tests custody, schema and execution only, not superiority. No optional stopping on the same test set. If sufficient independent tasks or classes cannot be secured, report descriptive feasibility and stop.

### Custody and evidence classification

Custodian and evaluator roles separated; name independent scorer. Freeze task schema, eligibility, estimand, thresholds, predictors, training data, baseline code, scoring plan, commitments and permissions before exposing task descriptions. Collect exposure/no-lookup attestation and restrict outcome retrieval during prediction. Freeze timestamped predictions for every eligible task; then independent custodian scores or releases permissible aggregate effects after receipt. No raw records leave custody. Publish all permissible outcomes, including failures. For public historical archives known to the predictor, class A only. Class B requires credible unexposed predictor and independent custody; prefer class C, predictions before outcomes exist. No data or approvals presumed. For nonpublic data, comply with institutional ethics and applicable data-use rules; see https://www.etrialstestbed.org/resources/terms-of-use and https://www.etrialstestbed.org/resources/preregistration .

### Acceptance checklist (must be completed by people outside IEL)

| Step | Evidence required | Status |
|---|---|---|
| External reviewer accepts Track A | Written agreement and returned independent run evidence | Pending |
| Partner agrees research question and task family | Dated joint protocol | Pending |
| Custodian and scorer named | Written role/access agreement | Pending |
| Data eligibility and ethics/terms verified | Custodian checklist and approval | Pending |
| Candidate and baselines run on eligible task interface | Frozen implementation, tests, predictions schema | Pending |
| Sample size/analysis plan and materiality approved | Timestamped protocol before evaluation | Pending |
| Predictions frozen and independently scored | Signed receipts, hashes, aggregate report | Pending |

**Current completion:** handoff and design prepared; no evaluation launched, no independently validated intervention, no external reproduction and no partnership. Stop before collection/scoring until the approvals and method are available.

## First request to a researcher

Review one task family, the estimand and the paired decision rule; identify the smallest useful independent reproduction or experiment-design question. The project offers reusable execution, branching and provenance infrastructure and transparent negative results. The reviewer need not adopt IdentityOS. No extra outreach is required today; existing messages have already initiated relevant conversations.
