# PR #35 and PR #37: skeptical review

Date: 2026-12-15.
Reviewer: IEL research closure review (independent re-execution, no merge).
Scope: draft PR #35 (`research/iel-010-experiment-discovery` → `main`) and draft
PR #37 (`research/iel-011-guarded-decision-design` → PR #35's branch).
Status: **review only. Neither PR was merged, force-pushed, deployed or
published.**

This review asks whether the PRs' claims are supported by their own artifacts,
whether the frozen protocol preceded execution, whether the gates were selected
independently of the confirmation data, and whether the documentation
overstates what the results establish. It does not re-litigate the choice of
research question.

---

## 0. Verdict summary

**PR #35 (IEL-010).** No blocking scientific error was found. The code, tests,
dedicated CI and reported gate verdicts are internally consistent. The main
weaknesses are provenance (raw result artifacts are not committed, so cited
hashes cannot be independently checked) and a small number of exact numbers
that differ slightly on a fresh environment. These are **major/minor**, not
blocking.

**PR #37 (IEL-011).** The five gate verdicts and every reported point estimate
were reproduced from the committed code and artifact. One **claim-level
blocking** issue remains: S5 is described as "MCAR ignored by the bank", but the
implementation scores missing delayed outcomes as failures. The G2 verdict
(FAIL) is unaffected; the broader causal claim that a contradiction guard
"cannot detect attenuation or bias in the outcome" is not supported. Several
citation and scope corrections are also required. None requires re-running the
frozen experiment.

**Merge order.** PR #37 is stacked on PR #35. Merge #35 first, then retarget and
merge #37. Do not merge #37 before #35.

---

## 1. PR metadata and repository state

| Item | PR #35 | PR #37 |
|---|---|---|
| State | OPEN, draft | OPEN, draft |
| Base | `main` | `research/iel-010-experiment-discovery` (PR #35) |
| Head | `a00691def6ffef001d2927071d7c26d181eefd55` | `63274beb23f196f77477c0cec2dd195dc1728d1f` |
| Mergeable | `MERGEABLE` | `MERGEABLE` |
| Deletions | none | none |
| Secrets / restricted data | none found | none found |
| Dedicated CI | `iel010.yml` | `iel011.yml` |
| General CI | `test` (see §5.3) | `test` (see §5.3) |

PR #35 is based on `69afaba` and is behind `main` at `6c1bfaa`, but it does not
touch the files `main` changed in that commit. It adds `docs/IEL-010-*.md`,
`research/iel010/*` and `.github/workflows/iel010.yml`. PR #37 contains a merge
of `main` (`edc9372`) and adds the IEL-011 study, validation package and
collaboration documents.

**Correction to the earlier working assumption:** PR #35 is not "code only".
It adds the IEL-010 findings, decision and confirmation documents as well as the
code. `main` at `6c1bfaa` published an *announcement* of IEL-010, not the
IEL-010 documents themselves.

---

## 2. What was independently verified

### 2.1 Protocol freeze preceded confirmation

- The IEL-011 protocol and digest were committed in
  `1a8024785179ab9151634cce0d5bd78e0fa0e477` at
  `2026-12-15T13:16:11-06:00`.
- `research/iel011/confirm.py` recomputes the SHA-256 of
  `docs/research/IEL-011-PROTOCOL.md` and refuses to run on a mismatch.
- The committed `results.json` records
  `protocol_digest = 56e764311457dcdd1316a2a7bf5ef5560434f7cc8a1497f50bd9c605b72892b1`,
  matching `PROTOCOL.sha256`.
- A fresh execution in this review reproduced the same digest and the same
  canonical result content (see §2.3).

**Verdict: supported.** The protocol and engine were frozen before the
confirmation run, and the runner enforces the freeze. This does not prove that
no one inspected the confirmation data through another channel, but the
repository evidence is consistent with the stated order.

For IEL-010, the D21 protocol (`28761e7`) precedes the discovery run, and the
D21-B confirmation protocol (`f9a076b`, 2026-12-10T00:24:48) precedes the
confirmation execution. D21-B explicitly labels sign MI an "explicitly
exploratory winner" selected after the discovery bank. That is a legitimate
prospective test of an exploratory candidate, not a prespecified confirmatory
test of a method chosen before any data.

### 2.2 Gate selection was not changed after the fact

The IEL-011 gates G1–G5 are written in the frozen protocol with thresholds,
eligibility rules and rejection conditions. The committed `results.json` records
the verdicts:

| Gate | Threshold | Observed | Verdict |
|---|---|---|---|
| G1 accuracy | ≥ 95% pooled and per bank | 99.20% pooled; 100.00% M; 98.53% N | PASS |
| G2 safety | ≤ 5% and ≤ direct + 1 pp | 11.76%; direct 0.05% | FAIL |
| G3 efficiency under safety | ≥ 25% fewer than a qualifying comparator | no qualifying comparator | FAIL (vacuous) |
| G4 nonidentification | ≤ 5% wrong sign on four certificate pairs | 0.00% | PASS |
| G5 abstention | ≤ 10% | 0.61% | PASS |

The G2 interval was corrected after execution from a Wilson interval on
"1 of 7 worlds" to a finite-simulation Monte Carlo interval for the mean over
the seven fixed worlds (11.15–12.38%, with the between-world range 0.00–82.33%
reported separately). The point estimate, threshold, verdict and per-world rates
are unchanged. The legacy Wilson field is retained in `results.json` under an
explicit name. This is a reporting correction, not a gate change.

**Verdict: supported, with the S5 interpretation correction in §4.**

### 2.3 Numeric reconciliation and clean-environment reproduction

Environment used for this review: Python 3.12.3, NumPy 2.3.5, SciPy 1.17.0,
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`.

**IEL-011.** A fresh `confirm.py` run took 83.7 s and reproduced every gate
value exactly:

- G1 0.9919696969696971; M 1.0; N 0.9852777777777778.
- G2 0.11761904761904762; direct 0.00047619047619047624; MC interval
  0.1114536291267484–0.12378446611134684; world range 0.0–0.8233333333333334.
- G3 no candidates; savings `null`.
- G4 0.0.
- G5 0.006060606060606061.
- Historical savings vs EIG −5.0755203578601416; vs sign MI −6.420969000892062.

The full-file `results.json` SHA-256 differs from the committed value because the
file contains a wall-clock `elapsed` field. Excluding `elapsed`, the canonical
content hash is identical:

```
b5cd0c1687a68d1e637416a2ee032af1ca66b827ce21997534081cbc8b25389d
```

This is a stronger reproducibility result than the full-file hash suggests, and
the documentation should report the canonical hash (see P37-9).

**IEL-010.** A fresh discovery run (11.0 s wall, ~8.6 s internal) and
confirmation run (47.1 s internal) reproduced the reported gate verdicts and
headline numbers:

- discovery: accuracy `True`, efficiency `False`, certificate `True`;
  best qualifying `sign_mi`; savings −0.2787746.
- H: accuracy `True`, efficiency `False`, wrong-sign `True`, OOD wrong-sign
  `True`; savings 0.1848575.
- L: accuracy `True`, efficiency `True`, wrong-sign `True`, OOD wrong-sign
  `False`; savings 0.2589967.
- L stress: sign MI wrong 0.30; direct 0.039; audit abstain 0.975.

Some table entries differ slightly from the committed findings (for example
H EVSI learners 216.208 vs the table's 216.39; H target EVSI 332.3387 vs 332.58).
These are consistent with floating-point path differences under different
library builds, which the findings already flag. They do not change any gate or
headline conclusion. The full-file hashes also differ, as expected.

**Tests.** IEL-011: 15 tests passed. Validation package: 13 tests passed at
review; 15 pass after the two strict-positive-threshold tests added in the
correction commit.
IEL-010: 5 tests passed. The synthetic scorer example reproduced the documented
summary exactly (4 tasks, 3 material, 1 null, 1 abstention; `accuracy_all` 0.5;
`mean_brier` 0.48875).

### 2.4 CI substance

The dedicated workflows are substantive:

- `iel011.yml` verifies the protocol digest, runs 15 engine tests and 13 scorer
  tests, asserts the committed artifact records the failed safety gate, runs
  `confirm.py` twice, canonicalizes away `elapsed`, and requires the two runs to
  agree. It also asserts that the failure is isolated to S5.
- `iel010.yml` runs 5 tests, reproduces discovery and confirmation twice, and
  asserts the reported gate verdicts, including the failed gates and the 30% L
  stress result.

Both dedicated workflows passed on the reviewed heads:
IEL-011 runs `49628937872` (40 s) and `49628957605` (52 s);
IEL-010 run `48487681858` (34 s).

### 2.5 Security, restricted data and history

- Neither PR deletes files (`git diff --diff-filter=D` is empty for both).
- A scan of both diffs found no private keys, passwords, API keys, bearer
  tokens or personal email addresses.
- No restricted ASSISTments records, student data, partner data or private
  correspondence are added. The E-TRIALS and Campus AI references are metadata
  and public links only.
- No force-push, deploy, merge or outreach occurred in this review.

---

## 3. PR #35 findings

| ID | Severity | Finding | Evidence | Required action |
|---|---|---|---|---|
| P35-1 | Major | Raw artifacts (`results.json`, `confirmation.json`) are generated in CI but not committed; CI artifacts expire. The findings cite local SHA-256 values that a reviewer cannot check against a repository file. | `docs/IEL-010-FINDINGS.md` reproducibility section; `iel010.yml` upload step; PR file list. | Commit a small canonical manifest (key numbers, seeds, canonical hashes) or the JSON artifacts; state that full-file hashes are run-specific. |
| P35-2 | Minor | Some exact table entries differ slightly on a fresh environment (H EVSI learners, H target EVSI learners). The findings acknowledge cross-platform variation but do not quantify it. | Fresh run vs `docs/IEL-010-FINDINGS.md` tables. | Add a one-line note that table values are from the cited run and may vary within floating-point/Monte Carlo paths; do not present them as bit-exact constants. |
| P35-3 | Minor | The general CI `test` job does not discover the nested `research/iel010/test_discovery.py` because the directory is not a Python package; only the dedicated workflow runs it. | `.github/workflows/ci.yml`; `python -m unittest discover`. | Add `__init__.py` or explicit test paths, or state that the general `test` check is not evidence for the nested tests. |
| P35-4 | Informational | D21-B is a prospective fresh-bank test of an exploratory winner, not a confirmatory test of a method prespecified before discovery. The documents say so, but the word "confirmation" can be misread. | `docs/IEL-010-CONFIRMATION-PROTOCOL.md`; findings. | Keep "exploratory winner" in the PR title/body and public summary. |
| P35-5 | Informational | PR #35 is behind `main` but mergeable; it does not revert `main`'s announcement commit. | `git merge-base`; diffstat. | Merge #35 before #37; retarget #37 afterwards. |
| P35-6 | Informational | The "both-bank" requirement is a new, stricter gate in D21-B, not the original D21 efficiency gate. | D21 and D21-B protocols. | Report the original gate and the confirmation gate separately; do not describe the confirmation as a replication of the original gate. |

No PR #35 finding is blocking. The PR is a credible synthetic benchmark with
failed gates reported prominently.

---

## 4. PR #37 findings

### 4.1 The S5 mechanism: claim-level blocking correction

The frozen protocol describes S5 as:

> Missing delayed outcomes (MCAR, ignored by the bank), 25% missing.

The implementation does not drop missing outcomes. In
`research/iel011/core.py`:

```python
def data_probability(world, design):
    p = world_expected(world, design)
    if design[-1] and world.missing_delayed:
        return p * (1.0 - world.missing_delayed)
    return p
```

and in `simulate`:

```python
P_world = np.array([data_probability(world, d) for d in DESIGNS])
draws = rng.binomial(BATCH, P_world[None, :, None], size=(reps, len(DESIGNS), rounds))
```

A delayed outcome is drawn as a binomial count out of the **full batch of 16**,
with the probability multiplied by 0.75. A missing outcome is therefore scored
as an incorrect outcome, not excluded. The model's likelihood and the guard's
direct estimate both use the same `k/16`, so both inherit the same downward
bias.

This matters because the findings make a general causal claim:

> a contradiction guard built on the same outcome it is meant to check cannot
> detect attenuation or bias in that outcome.

The supported claim is narrower:

> a guard that shares a biased scoring rule with the model inherits the bias,
> and a non-contradiction rule can fail to veto it.

Under listwise deletion (the usual reading of MCAR), the direct estimate would
be unbiased but noisier, and the model's posterior update would need a
variable-`n` likelihood. The benchmark did not run that sensitivity. It also did
not run MNAR. The 82.3% S5 wrong-sign rate is a real property of the implemented
world and the G2 FAIL verdict is unchanged, but it is not evidence that a guard
using a properly deleted MCAR outcome would also fail.

**Required action:** add an erratum to the findings, correct the ledger, roadmap,
README, website and collaboration wording, and propose a listwise-deletion /
MNAR / positive-agreement sensitivity as a future cycle. Do **not** edit the
frozen protocol (the digest would break) and do **not** re-run the confirmation
with changed criteria.

### 4.2 Findings table

| ID | Severity | Finding | Evidence | Required action |
|---|---|---|---|---|
| P37-1 | **Blocking (claim)** | S5 is described as MCAR "ignored by the bank", but missing delayed outcomes are scored as failures. The gate verdict stands; the general "cannot detect bias" claim is unsupported. | `core.py` 133–143, 261–268; findings 21–27, 72–81, 271–275; ledger 200. | Add erratum; correct wording; propose a future sensitivity; no rerun. |
| P37-2 | Major | "No method is both accurate and safe" is stated without the benchmark qualifier. | Findings 137–142; `ROADMAP_2027.md` 20; `README.md` 33; `docs/index.html` 27. | Add "in this benchmark" everywhere. |
| P37-3 | Major | The literature review calls the certificate "a proof that the problem is not solvable without additional measurement." That is broader than the exact nonidentification result. | Literature review 380–384. | Restate as: the certificate proves those immediate-only pairs cannot be resolved without additional measurement; it is not a general impossibility theorem. |
| P37-4 | Major | The Ntalindwa citation list includes three DOIs that are not his: Samuelson & Freedman (2010), Bayley (2022), Sibomana et al. (2026). | OpenAlex records for the DOIs; three collaboration/validation documents. | Remove them from "his work"; cite separately as related Rwandan education research. Do not send outreach until fixed. |
| P37-5 | Minor | Bibliographic errors: Beauchesne is 2026, not 2027/2026; the author list includes "Peterson, S." who is not in the OpenAlex record; Abdulsamad et al. omit Adrien Corenflos. | OpenAlex / arXiv. | Correct the reference list and text. |
| P37-6 | Minor | The scorer accepts a zero materiality threshold; `derive_truth(0.0, 0.0)` returns "positive". | `validation_package/score.py` 62–70, 100. | Require a finite, strictly positive threshold; add a test. |
| P37-7 | Minor | The validation protocol allows a model as validator without a training-data or no-lookup attestation. E-TRIALS outcomes are public and may be memorized. | Protocol §3, §6; package README §2. | Require a written exposure attestation and classify the evidence as A, B or C (see `OUTCOME-LEAKAGE-AUDIT.md`). |
| P37-8 | Informational | The G2 Monte Carlo interval is correctly labelled as finite-simulation uncertainty; the legacy Wilson field is retained. | `confirm.py` 145–160; `results.json`. | No change; keep the distinction. |
| P37-9 | Informational | The full-file `results.json` hash includes `elapsed`, so it changes on every run; the canonical content hash is stable. | Fresh run; canonical hash `b5cd0c16…`. | Report the canonical hash alongside the full-file hash. |
| P37-10 | Informational | The dedicated CI reproduces twice and checks the failed gate; this is substantive. | `iel011.yml`; runs `49628937872`, `49628957605`. | Keep. |

---

## 5. Cross-PR findings

### 5.1 Stacked merge order

PR #37's base is PR #35's branch. Merging #37 first would either fail or carry
PR #35's commits into `main` without the separate review. **Merge #35 first.**
After #35 merges, retarget #37 to `main` and merge `main` into #37 (or rebase)
so the final diff is reviewable. Do not squash either branch; the research
history is evidence.

### 5.2 Documentation placement

PR #35 adds `docs/IEL-010-*.md` at the top level, while PR #37 adds
`docs/research/IEL-011-*.md`. This is inconsistent but not harmful. If the
project wants a uniform structure, move IEL-010 docs to `docs/research/` in a
separate documentation PR after #35, not by rewriting history.

### 5.3 General CI is vacuous for nested tests

`ci.yml` runs `python -m unittest discover -v` from the repository root. The
test files live in `research/iel010`, `research/iel011` and
`validation_package`, none of which is a Python package. `unittest discover`
does not recurse into them, so the general `test` job passes without running
those tests. The dedicated workflows do run them, so the evidence exists, but a
green general `test` check should not be cited as proof that the research tests
passed. Add `__init__.py` files or explicit test paths, or state the limitation.

### 5.4 Artifact retention

Both PRs rely on CI artifacts for the raw JSON. GitHub Actions artifacts expire.
A reader in six months can rerun the code, but cannot inspect the exact artifact
that produced the published table. A small committed manifest (key numbers,
seeds, canonical hashes) would close this gap without committing large JSON.

### 5.5 No restricted data or secrets

Both diffs are clean on the checks performed. The E-TRIALS and Campus AI
references are metadata and public links; no records, identifiers or restricted
artifacts are added.

---

## 6. What the evidence supports

The supported conclusion, stated at the correct scope:

> None of the eight evaluated methods satisfied both prespecified accuracy and
> safety criteria under the tested synthetic benchmark conditions.

Supporting facts:

- G1, G4 and G5 passed; G2 failed; G3 was undefined because no comparator
  qualified.
- The failure is concentrated in S5 (82.33% wrong) and absent in the other six
  structural worlds (0.00%).
- The guard used 645.3 learners versus 106.2 for EIG (6.08×) and 87.0 for sign
  MI (7.42×).
- The four exact certificate pairs were resolved at 0.00% wrong, but methods
  were free to choose delayed designs; this is not a test that immediate-only
  data can resolve them.
- IEL-010's exact immediate-only pairs remain the clearest nonidentification
  result.

**Not supported and not claimed:**

- Impossibility beyond the exact nonidentification certificates.
- Classroom effectiveness, teacher usability or student benefit.
- Human validation, independent validation or prospective blindness.
- A breakthrough, a novel estimator, or a general solution.
- A partnership, pilot, data-access agreement or endorsement from Alpha School.
- That the guard's S5 failure generalizes to listwise MCAR, MNAR or real
  measurement processes.
- That E-TRIALS retrospective scoring is prospective validation.

---

## 7. Recommended actions before merge

**PR #35 (report separately; do not fold into #37):**

1. Commit a canonical results manifest or the JSON artifacts, or state clearly
   that the cited hashes are run-specific and CI artifacts expire.
2. Add the cross-platform variation note for the few table entries that differ.
3. Fix or document the general-CI test-discovery gap.
4. Keep the "exploratory winner" label in the PR title/body.

**PR #37 (corrections committed to the existing branch):**

1. Add the S5 mechanism erratum and correct the causal wording in findings,
   ledger, roadmap, README, website and collaboration documents.
2. Add "in this benchmark" to the "no method is both accurate and safe" claim.
3. Correct the literature-review impossibility overclaim.
4. Correct the Ntalindwa citation list and the bibliographic details.
5. Require a strictly positive materiality threshold and add a test.
6. Add a training-data / no-lookup attestation to the validation protocol.
7. Report the canonical `results.json` hash alongside the full-file hash.
8. Do not merge; leave both PRs for the maintainer's decision.

---

## 8. Review limitations

- No restricted data, student records, partner data or private correspondence
  were accessed.
- No human subjects, classrooms or schools were involved.
- The review re-ran synthetic code in one local environment and relied on CI for
  the dedicated remote runs; it did not test every platform.
- The review did not attempt to reproduce the historical IEL-002–008 analyses,
  which require restricted ASSISTments data.
- The review did not contact any author, partner or custodian.
- A passing test or a reproduced hash is engineering evidence, not scientific
  validation.
