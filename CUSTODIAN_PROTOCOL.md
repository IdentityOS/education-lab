# Custodian protocol — outcome-free design handoff

Status: **procedure defined; no design manifest has been produced yet.** The
assistant is not an independent custodian and did not read the design files.

## Why this exists

The external dataset (OSF `59shv`) contains candidate design files and clearly
outcome-bearing files in the same project. Reading the wrong file before the
prediction protocol is frozen would destroy the scientific value of any later
validation, because predictions could be tuned to known results.

Separate files are not blinding. A separate prompt is not blinding. Blinding
requires a person or process that is independent of the analyst, with no path to
outcomes leaking into the design manifest.

## Roles

- **Custodian (independent of the analyst).** Holds the restricted dataset.
  Opens only the design sources. Produces an outcome-free manifest. Does not see
  the analyst's predictions before the manifest hash is fixed.
- **Analyst (IEL).** Receives only the manifest and its SHA-256. Generates
  predictions from the unchanged reference engine. Never sees outcomes.
- **Unblinder (a second, separate role).** After the frozen prediction hash is
  committed, supplies aggregate arm summaries for scoring.

One person must not hold all three roles.

## Custodian steps

1. Work on a separate machine/account with a copy of the OSF files obtained from
   the original source, per the ASSISTments terms (no redistribution).
2. Open **only** the design sources (the two design CSVs and, if needed, the
   dataset description PDF). Do **not** open the processed outcomes CSV, the
   dataset zip, or the paper PDF.
3. If a design source cannot be read without exposing outcomes, stop and report
   the specific file and column. Do not guess.
4. Export one row per prespecified contrast with **exactly** these fields:
   `trial_id`, `control`, `treatment`, `endpoint`, `unit`, `intervention`,
   `population`, `practical_margin`.
   - `trial_id`: pseudonymous trial label from the design source.
   - `control` / `treatment`: arm labels, not outcomes.
   - `endpoint` + `unit`: one of the engine-supported pairs (see
     `INTERVENTION_SUPPORT.md`).
   - `intervention`: a supported intervention class, else mark the contrast for
     an `unsupported` prediction later.
   - `population`: a short outcome-free description.
   - `practical_margin`: the smallest effect the study treats as meaningful, in
     the endpoint's unit.
5. Do not include arm sizes, means, variances, effects, p-values, intervals, or
   any per-student rows.
6. Validate and hash the manifest:

   ```bash
   python custodian_design.py validate designs.json --out designs.frozen.json
   ```

   The validator rejects unknown fields, outcome-like field names, duplicate
   contrasts, identical arms, missing context, and negative margins. It emits a
   canonical SHA-256.

7. Send the analyst `designs.frozen.json` (or just its payload + hash). Keep the
   raw sources and any outcomes in the custodian environment.
8. Record in the lab notebook: which files the custodian opened, at what time,
   and the manifest hash. Describe prior public knowledge of results; do not
   call it blind if results were already known.

## Analyst steps

1. Run `python custodian_design.py classify designs.json` to split
   supported from unsupported contrasts.
2. For supported contrasts, produce predictions with the reference engine,
   keeping the model and protocol revision fixed.
3. For unsupported contrasts, emit `status: "unsupported"` with a reason. Do not
   fabricate an effect.
4. Freeze:

   ```bash
   python trial_validation.py freeze designs.json predictions.json frozen.json
   ```

5. Commit the protocol, model revision, `designs.frozen.json` hash, and
   `frozen.json` hash **before** outcomes are released, where publication is
   permitted. The hash is tamper evidence, not a trusted timestamp or proof of
   blinding.

## Unblinding and scoring

1. After the freeze is committed, the unblinder supplies aggregate arm summaries
   in the schema accepted by `trial_validation.py score`:
   `trial_id`, `control`, `treatment`, `endpoint`, `unit`, `n_control`,
   `n_treatment`, `mean_control`, `mean_treatment`, `var_control`,
   `var_treatment`.
2. Score once. Report:
   - mean absolute effect error;
   - sign/direction agreement outside the practical margin;
   - no-effect baseline (absolute actual effect);
   - simulation-interval coverage where intervals were supplied;
   - unsupported and missing-outcome counts;
   - coverage of supported versus unsupported experiments.
3. Do not pool incomparable endpoints or units. The scorer groups by
   `(endpoint, unit)` for this reason.
4. Do not use naive individual-randomization standard errors for clustered or
   repeated-assignment trials. The current scorer uses a simple approximation
   and says so; a cluster-adjusted contrast schema is required before scoring
   those trials.
5. Do not tune against revealed outcomes and then describe the same trials as
   independent validation.

## Failure modes to report, not hide

- A design file that cannot be separated from outcomes.
- A trial whose endpoint the engine cannot emit.
- A trial whose assignment structure needs clustered inference.
- A design source that reveals results (e.g. arm labels that encode outcome).
- Any accidental exposure of an outcome value.
