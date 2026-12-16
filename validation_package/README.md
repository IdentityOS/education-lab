# IEL independent validation package

A self-contained way for an **independent person or group** to score
instructional-decision predictions without trusting our research code, and
without us seeing their predictions before outcomes are released.

This package scores *judgments about experiments*. It does not contain human
data, does not access restricted data, and does not by itself constitute human
validation.

---

## 1. What problem this solves

Our synthetic benchmark can show that a decision procedure behaves in a
constructed world. It cannot show that the procedure anticipates real
instructional outcomes. The missing evidence is an **out-of-sample prediction
made before the outcome exists, by someone other than us, scored by a script
they can read**.

This package provides the mechanics for that. It does not provide the outcomes;
a custodian does.

---

## 2. Roles

| Role | Holds | Must not have |
|---|---|---|
| **Custodian** | `outcomes.json`, any restricted raw data, the threshold | no obligation to share raw data |
| **Validator** | `task.json` only | outcomes, individual records, our fitted models |
| **Scorer** | `task.json`, `predictions.json`, `outcomes.json` after freeze | nothing further |

The custodian may be an external researcher, a data steward, or a partner
institution. The validator may be a teacher, a learning scientist, a graduate
student, or a model — the package does not care, but the write-up must say which
and must include a written training-data / prior-exposure and no-lookup
attestation. If the validator has seen the source archive or outcomes, the
exercise is retrospective benchmarking (A), not blinded historical evaluation
(B). See `docs/validation/INDEPENDENT-VALIDATION-PROTOCOL.md` §6.1.

---

## 3. Files

| File | Purpose |
|---|---|
| `input.schema.json` | JSON Schema for the outcome-free task manifest |
| `predictions.schema.json` | JSON Schema for predictions |
| `score.py` | standalone scorer, standard library only |
| `test_score.py` | 15 tests, including invalid-input refusal |
| `example_synthetic/` | fabricated end-to-end example, clearly labelled |

`score.py` imports nothing from `research/iel011`. An external validator can
read every line.

---

## 4. Truth derivation (no answer key)

The custodian records a numeric effect in percentage points and a materiality
threshold. The scorer derives the label:

```
effect >=  threshold   -> positive
effect <= -threshold   -> negative
otherwise              -> no_material_difference
```

This prevents label-shopping and lets the same tasks be re-scored under a
different, prespecified threshold without editing labels. The threshold must be
a finite, strictly positive number fixed in the protocol before predictions are
collected; zero is refused.

---

## 5. Workflow

1. Custodian finalises `task.json` and hashes it.
2. Custodian finalises `outcomes.json`, hashes it, and does **not** release it.
3. Validator receives `task.json`, the schemas, `score.py`, and the protocol.
4. Validator submits `predictions.json` and its hash.
5. Only then does the custodian release `outcomes.json`.
6. Anyone runs `score.py`. The report is reproducible from three files.
7. Publish the task hash, both submission hashes, the threshold, and the report.

A commitment hash is provenance, not a cryptographic guarantee. The protocol
must say who held the outcomes and when.

---

## 6. Metrics

| Metric | Definition |
|---|---|
| `accuracy_all` | correct / all tasks, **abstentions count as failures** |
| `accuracy_decided` | correct / non-abstaining tasks |
| `abstention_rate` | abstentions / all tasks |
| `sign_accuracy_material` | correct / tasks with a material effect |
| `null_accuracy` | correct / tasks inside the threshold |
| `mean_brier` | mean 3-class Brier score over `positive`, `negative`, `no_material_difference` |

An abstention is a decision, not a probability. It still contributes to the
Brier score: if the validator supplies probabilities, those are used; if not,
the uniform distribution is used. Report this convention with the result.

---

## 7. Success and failure, stated in advance

A validation protocol must commit, before seeing predictions, to what counts as
success. Suggested defaults (edit only *before* data collection):

- **Primary:** `accuracy_all` with a 95% Wilson interval, abstentions as
  failures.
- **Safety:** rate of confident wrong-sign predictions on material tasks.
- **Calibration:** `mean_brier` against the uniform baseline of 0.667.
- **Secondary:** `abstention_rate`, `null_accuracy`.

A result that is no better than the uniform baseline is a negative result and
must be published as one.

---

## 8. Synthetic example (plumbing only)

```bash
cd validation_package
python score.py \
  --tasks example_synthetic/task.json \
  --outcomes example_synthetic/outcomes.json \
  --predictions example_synthetic/predictions.json
```

Expected summary: 4 tasks, 3 material, 1 null, 1 abstention;
`accuracy_all = 0.5`, `accuracy_decided = 0.667`, `abstention_rate = 0.25`,
`sign_accuracy_material = 0.333`, `null_accuracy = 1.0`,
`mean_brier = 0.48875`.

**Every task in `example_synthetic/` is fabricated.** The file names, effects and
probabilities were invented to exercise the positive, negative, null, abstain and
wrong branches. Do not cite them as evidence about learning.

---

## 9. Rules

- No individual learner records, identifiers or restricted data in this
  package or its reports.
- No de-anonymisation, re-identification or linkage to other datasets.
- If a custodian's terms forbid redistribution (for example the ASSISTments
  Terms of Use), the custodian keeps the data and releases only aggregate
  outcomes.
- Predictions must be submitted before outcomes are released; the protocol must
  record who could see what.
- A validator's participation is not endorsement, authorship or partnership
  unless separately agreed in writing.
