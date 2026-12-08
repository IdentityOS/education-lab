# E-TRIALS: human custodian handoff

**Waiting for an independent human custodian. No external trial predictions are
frozen and no randomized outcomes have been scored.**

## Files to inspect

Obtain files yourself from https://osf.io/59shv/ (DOI
`10.17605/OSF.IO/59SHV`); the terms prohibit redistribution.
Use a separate account/machine inaccessible to the prediction analyst.

1. Read `license.txt`.
2. Inspect `experiment_descriptions.csv` and `experiment_conditions.csv`.
3. Only if needed to resolve schema/design definitions, inspect
   `experiment_dataset_2021-09-23_description.pdf`.
4. Inspect `problem_type_ids.csv` only if necessary to map planned item types.

These are **candidate sources**, not certified outcome-free files. An independent
custodian may encounter results during screening. If so, record the exposure
privately, extract only pre-treatment design facts, and never send the exposed
text to the analyst. If design cannot be separated reliably, return
`blocked: design inseparable from outcomes` without the outcome.

Do not open the paper `Exploring Common Trends in Online Educational
Experiments.pdf`, `processed_experiment_data.csv`, or
`experiment_dataset_2021-09-23.zip` during design preparation.

## Deliver three small files

### 1. `designs.json`: scoring identities, one row per contrast/endpoint

```json
[{
  "trial_id": "source-trial-id",
  "control": "source-control-label",
  "treatment": "source-treatment-label",
  "endpoint": "assessment_accuracy",
  "unit": "proportion",
  "intervention": "stopping_rule_consecutive_correct",
  "population": "pre-treatment eligibility, setting, grade and skill coverage",
  "practical_margin": 0.05
}]
```

Values above illustrate the format, not any actual trial. Preserve actual
endpoint definitions; do not rename a delayed test to immediate assessment to
make it fit. Retain unsupported designs and explain exclusions separately.
The practical margin must be prespecified independently of observed effects;
if unavailable, mark the contrast blocked in the sidecar until agreed.

### 2. `execution_designs.json`: complete executable design sidecar

```json
{
  "schema": "iel-execution-design-handoff-v1",
  "trials": [{
    "trial_id": "source-trial-id",
    "source_locations": ["file, row/key or PDF page; no source excerpts"],
    "population": {
      "eligibility": "pre-treatment criteria",
      "grade_range": "documented range",
      "setting": "documented setting",
      "skills": ["source skill labels"],
      "baseline_state_rule": "pre-treatment initialization rule",
      "sampling_weights": "design-based weights or unavailable"
    },
    "assignment": {
      "unit": "individual, class, school or other",
      "repeated_assignment": false,
      "blocking_and_clustering": "documented structure",
      "carryover_and_washout": "documented rule or not applicable"
    },
    "arms": [{
      "label": "source-control-label",
      "consecutive_correct": 3,
      "practice_cap": 40,
      "practice_schedule": "fixed sequence or complete selection algorithm",
      "practice_item_pool": ["source item/type IDs; no student IDs"],
      "assessment_item_pool": ["source item/type IDs"],
      "assessment_length": 12,
      "assessment_selection": "fixed sequence or sampling rule",
      "assessment_timing": "immediate or documented delay",
      "hinted_success_counts": true,
      "reset_and_retry_rules": "documented rule",
      "feedback_and_other_differences": "all arm differences"
    }],
    "endpoints": [{
      "endpoint": "assessment_accuracy",
      "unit": "proportion",
      "scoring": "numerator, denominator, item weighting",
      "observation_window": "documented window",
      "missingness_and_attrition_rule": "prespecified handling",
      "analysis_population": "ITT or other prespecified population",
      "practical_margin_source": "pre-outcome justification"
    }],
    "mapping": {
      "source_to_model_skills_and_items": "explicit mapping or unavailable",
      "mapping_basis": "outcome-free basis; no fitted external responses"
    },
    "missing_parameters": [],
    "unsupported_features": []
  }]
}
```

Supply **both arms** and all endpoints. Example numbers are illustrative.
Use `null` plus a `missing_parameters` entry for unknowns, never guessed defaults.
Do not extract realized arm sizes, response distributions, treatment effects,
post-treatment attrition counts, student records, or any fitted donor pools.

This sidecar is a human-review schema, not yet an executable importer.
The existing classifier checks labels/units only; it cannot approve a design.
The prediction analyst must validate every parameter and mapping before
implementing a trial runner. See `TRIAL_PREDICTION_REQUIREMENTS.md`.

### 3. `custodian_attestation.json`

Record custodian name/role, independence from prediction work, access separation,
files inspected and dates, prior results knowledge or accidental exposure
(yes/no; no outcome details), extraction procedure, unresolved ambiguities,
and SHA-256 of each delivered file. Confirm no outcome-derived text or numbers
are included. Review free-text fields as well as field names.

## Freeze and release sequence

1. Custodian commits/hashes the design delivery before seeing predictions.
2. Analyst runs `python custodian_design.py validate designs.json`, then manually
   reviews the complete sidecar for applicability and missing parameters.
   The validator does not detect outcomes hidden in free text.
3. Analyst fixes model revision, population/item mapping, parameters, seeds,
   endpoint definitions and unsupported reasons. Generate predictions only
   for fully specified, representable contrasts.
4. Run `python trial_validation.py freeze designs.json predictions.json frozen.json`.
   Commit the protocol, model fingerprint, sidecar digest and frozen prediction
   digest **before any outcomes are released**.
5. Only then may a separate unblinding role provide authorized aggregate outcomes.
   Individual-randomization summaries can use the existing scorer. Clustered or
   repeated-assignment designs require adjusted contrasts and an extended schema
   first; never feed them into the naive individual scorer.

Report error, direction agreement, zero-effect baseline, descriptive interval
coverage, exclusions and missing outcomes separately by comparable endpoint/unit.
No tuning after release. A digest is integrity evidence, not proof of blinding.
The analyst's possible prior knowledge must also be disclosed.
