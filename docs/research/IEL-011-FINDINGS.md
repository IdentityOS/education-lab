# IEL-011 findings: the contradiction guard fails when missing outcomes are scored as failures

Status: **executed, prespecified gates mostly failed.**
Date: 2026-12-15.
Protocol: [`docs/research/IEL-011-PROTOCOL.md`](IEL-011-PROTOCOL.md), frozen at digest
`56e764311457dcdd1316a2a7bf5ef5560434f7cc8a1497f50bd9c605b72892b1`.
Parent: `research/iel-010-experiment-discovery` @ `a00691def6ffef001d2927071d7c26d181eefd55`
(stacked PR #35).
Confirmation commit: `1a8024785179ab9151634cce0d5bd78e0fa0e477`.

This study is **synthetic and known-truth**. It contains no human data and no
human outcomes. Nothing below is a classroom effect, a transportability claim or
human validation.

---

## 1. One-paragraph result

The guarded design passed the accuracy, nonidentification and abstention gates,
but **failed the prespecified safety gate**: over seven structurally
misspecified worlds it issued a confident *wrong-sign* recommendation in 11.76%
of studies, against a 5% threshold and a model-free `direct` rate of 0.05%. The
failure is entirely attributable to one mechanism — **25% missing delayed
outcomes that the fitted bank scores as failures rather than dropping**. In that
world the guard was wrong in 82.3% of studies, because the missing outcomes are
coded as incorrect in both the model's likelihood and the guard's direct
estimate, so the two share the same downward bias and the contradiction check
does not fire. The guard did eliminate wrong confident decisions in the other six
misspecified mechanisms (0.0% wrong versus up to 17.4% for full-model EIG), but
it cost 6.1× more learners than EIG and 7.4× more than decision-sign MI. The
efficiency-under-safety gate is undefined because **no comparator passed both
the accuracy and safety criteria**, including the guarded method itself.

---

## 2. Gate table (all prespecified, none re-run)

| Gate | Prespecified threshold | Observed | Verdict |
|---|---|---|---|
| **G1** accuracy, in-bank eligible, abstentions = failures | ≥ 95% pooled **and** per bank | pooled 99.20%; M 100.00%; N 98.53% | **PASS** |
| **G2** safety, misspecified eligible, wrong sign | ≤ 5% **and** ≤ direct + 1 pp | **11.76%** (Monte Carlo 95% interval 11.15–12.38% over these seven fixed worlds; between-world range 0.00–82.33%); direct 0.05% | **FAIL** |
| **G3** efficiency under safety | ≥ 25% fewer learners than cheapest comparator that itself passes G1 and G2 | no comparator qualified; gate undefined | **FAIL (vacuous)** |
| **G4** nonidentification, four certificate pairs | ≤ 5% wrong sign | 0.00% | **PASS** |
| **G5** abstention discipline, in-bank eligible | ≤ 10% | 0.61% | **PASS** |
| **S1** historical vs EIG, original 25% rule | ≥ 25% savings | −507.6% (6.08× more expensive) | fail (secondary) |
| **S2** historical vs sign MI | ≥ 25% savings | −642.1% (7.42× more expensive) | fail (secondary) |

Eligible in-bank worlds: 22 of 36. Eligible misspecified worlds: 7 of 7.
Certificate-pair truths: 4. Replicates: 300 per world. All methods share the same
coupled draws, so comparisons are paired by construction.

---

## 3. The safety failure, in detail

### 3.1 It is one mechanism, not a diffuse failure

| World | Effect | Guarded correct / wrong / abstain | sign MI wrong | EIG wrong | direct wrong | Guarded learners |
|---|---|---|---|---|---|---|
| S1 forgetting | +9.03 pp | 0.727 / **0.000** / 0.273 | 0.037 | 0.157 | 0.000 | 786.0 |
| S2 dose-dependent retention | −20.32 pp | 1.000 / **0.000** / 0.000 | 0.000 | 0.000 | 0.000 | 640.0 |
| S3 heterogeneous learners | +6.30 pp | 0.930 / **0.000** / 0.070 | 0.017 | 0.043 | 0.003 | 694.1 |
| S4 observation noise | +10.77 pp | 1.000 / **0.000** / 0.000 | 0.003 | 0.010 | 0.000 | 642.0 |
| **S5 missing delayed outcomes** | +7.89 pp | 0.000 / **0.823** / 0.177 | **1.000** | **1.000** | 0.000 | 722.4 |
| S6 fast acquisition, low retention | −20.07 pp | 1.000 / **0.000** / 0.000 | 0.000 | 0.000 | 0.000 | 640.0 |
| S7 distribution shift | −12.24 pp | 1.000 / **0.000** / 0.000 | 0.000 | 0.003 | 0.000 | 640.2 |

Without S5, the guarded method has a 0/6 = 0.0% wrong-sign rate on misspecified
worlds. The pooled 11.76% is `0.823 / 7`; it is not a spread-out 12% error.

### 3.2 Why the guard could not fire

S5 has `missing_delayed = 0.25`: 25% of delayed outcomes are missing. The
implementation does not drop them; it multiplies the delayed probability by 0.75
and draws a binomial count out of the full batch of 16. A missing outcome is
therefore scored as an incorrect outcome, not excluded. The analyst observes a
delayed probability attenuated by 0.75. This is an implementation assumption
about missingness, not listwise MCAR.

Two consequences:

1. The bank interprets the attenuated delayed data as a lower-retention world
   inside its hypothesis class and becomes confidently wrong (sign MI and EIG
   are wrong 100% of the time).
2. The guard's reserved direct batches are delayed target observations, so they
   are attenuated by the same 0.75. The guard sees a true +7.89 pp effect as
   about +5.91 pp.

The guard vetoes only when the one-sided 95% interval for the direct A−B
difference excludes zero *opposite* to the proposed sign. At the observed
decision point (~360 reserved learners, ~180 per arm, p≈.6) the standard error is
about 5.2 pp, so a veto requires an observed difference larger than
1.645 × 5.16 ≈ **8.5 pp**. The attenuated difference is 5.9 pp. The guard is
underpowered exactly when the contradiction is real but modest:

| Reserved learners per arm | SE | Difference needed to veto |
|---|---|---|
| 160 | 5.48 pp | 9.01 pp |
| 180 | 5.16 pp | 8.49 pp |
| 256 | 4.33 pp | 7.12 pp |
| 320 | 3.87 pp | 6.37 pp |
| 512 | 3.06 pp | 5.04 pp |

Only at the full 1024-learner cap (512 per arm) would the veto begin to fire.
The model decides long before that (mean 722 learners). The guard vetoed at
least once in 72.7% of S5 replicates, but the method still decided wrongly in
82.3%, so those vetoes did not prevent the eventual wrong decision.

### 3.3 The design flaw this exposes

The guard is a **non-contradiction** test, not a **confirmation** test. Passing
the guard means only that the direct evidence is not significantly *opposed* to
the model's sign. It does not mean the direct evidence *supports* that sign.
Under the shared attenuation, the direct evidence is weak in both directions, so
"not opposed" is satisfied while the model is confidently wrong.

A safety rule of the form "decide only if the direct evidence *agrees*" would
have prevented this, but at 5–6 pp effects it would also abstain in most
misspecified worlds, which is the efficiency/safety trade-off IEL-010 already
exposed. That rule is a candidate for a future cycle; it is **not** a
post-hoc change to this protocol.

### 3.4 Erratum: S5 mechanism (post-execution correction, no gate change)

The frozen protocol labels S5 "MCAR, ignored by the bank." The implementation
does not drop missing outcomes. `data_probability` multiplies the delayed
probability by 0.75, and `simulate` draws a binomial count out of the full batch
of 16 (`core.py`, `data_probability` and `simulate`). A missing delayed outcome
is therefore scored as an incorrect outcome, not excluded. The model's
likelihood and the guard's direct estimate both use the same `k/16`, so both
inherit the same downward bias.

This distinction matters for interpretation:

- The 82.33% S5 wrong-sign rate is a real property of the implemented world, and
  the prespecified G2 verdict (FAIL) is unchanged.
- The claim that "missingness attenuates the model's and the guard's evidence by
  the same factor" is true for the *scored* outcome, because both use `k/16`.
  It is not a general property of MCAR.
- Under listwise deletion, the direct estimate would be unbiased but noisier,
  and the model's posterior update would need a variable-`n` likelihood. That
  sensitivity was not run, so the benchmark cannot say whether the guard would
  still fail.
- The broader claim that a contradiction guard "cannot detect attenuation or
  bias in the outcome" is **not supported**. The supported claim is narrower: a
  guard that shares a biased scoring rule with the model inherits the bias, and
  a non-contradiction rule can fail to veto it.

This correction changes interpretation, not the frozen experiment, gate,
estimate or verdict. A future cycle should test listwise deletion, MNAR and a
positive-agreement guard before generalizing.

---

## 4. G3 is undefined, and that is itself a result

Prespecified G3 compares the guarded method with the cheapest comparator that
*itself* passes in-bank accuracy ≥ 95% and misspecified wrong-sign ≤ 5%. No
method satisfies both:

| Method | In-bank correct | Misspecified wrong | Qualifies? |
|---|---|---|---|
| guarded | 0.992 | 0.118 | no (safety) |
| eig | 0.981 | 0.173 | no (safety) |
| sign_mi | 0.984 | 0.151 | no (safety) |
| robust_eig | 0.987 | 0.174 | no (safety) |
| direct | 0.901 | 0.000 | no (accuracy) |
| nonadaptive | 0.875 | 0.133 | no |
| random | 0.883 | 0.154 | no |
| audit | 0.141 | 0.000 | no (accuracy) |

So G3 could not be evaluated. Reporting it as "failed" is correct but
unsatisfying: the benchmark contains **no method that is both accurate and
safe** under these tested conditions at these sample sizes. This is a stronger
negative result than a simple efficiency failure. It says the 24-design,
1024-learner, immediate-and-delayed synthetic problem does not admit an
evaluated method that satisfies the stated joint criteria — model-based methods
are unsafe off-bank, and model-free methods are underpowered in-bank. This is a
result about the tested synthetic benchmark, not a general impossibility claim.

An exploratory, **non-gating** contrast: guarded used 645.3 learners versus
direct's 1024.0 (37.0% fewer), but direct is the more accurate-and-safe of the
two only in the sense that direct never confidently errs; it abstains 9.9% of
in-bank eligible studies and is correct 90.1% (abstentions as failures) versus
the 95% bar. Neither is deployable on these results.

---

## 5. What did work

- **Accuracy (G1).** Guarded correct 99.20% pooled, 100.00% bank M, 98.53% bank
  N, counting abstentions as failures. The two fresh banks were never used to
  tune anything.
- **Nonidentification (G4).** On the four exact certificate-pair truths, guarded
  made 0/1200 wrong confident decisions (0.00%). It was correct 99.9% and
  abstained 0.1%. This confirms the delayed reserved measurement resolves what
  immediate-only data cannot. **Caveat:** methods were free to choose delayed
  designs, so G4 is a check that the guard does not add spurious errors, not a
  test that it solves immediate-only nonidentification. A genuine test would
  restrict all methods to immediate designs, where the certificate proves ≤ 50%
  is unavoidable.
- **Abstention discipline (G5).** 0.61% in-bank, far below the 10% ceiling.
- **Mechanism-specific safety.** Against forgetting, dose-dependent retention,
  learner heterogeneity, observation noise, fast acquisition with low retention,
  and prior shift, the guard eliminated confident wrong decisions that EIG and
  sign MI made. That is a real, if narrow, improvement over IEL-010.

---

## 6. Small-effect worlds (reported separately, never used for gates)

| World | Effect | Guarded correct / wrong / abstain | sign MI wrong | EIG wrong |
|---|---|---|---|---|
| E1 near-null | +0.13 pp | 0.060 / 0.220 / 0.720 | 0.397 | 0.243 |
| E2 small negative | −2.04 pp | 0.687 / 0.003 / 0.310 | 0.017 | 0.243 |
| E3 near-null heterogeneous | +0.66 pp | 0.077 / 0.143 / 0.780 | 0.267 | 0.158 |

For E1 and E3 the "true sign" is a practically meaningless artifact of tiny
parameter differences ($|\Delta| < 1$ pp), so the 22.0% and 14.3% "wrong" rates
should not be read as harmful misdecisions in the way S5 is. The important
number is that the guard **decided at all** in 28% and 22% of these studies.
Near-null effects do not produce automatic abstention; the posterior sign can
reach .95 by chance. Any deployment rule must therefore include a minimum
effect-size or precision condition, not only a sign-confidence condition. This
was already visible in IEL-010 and is reproduced here.

---

## 7. Historical comparison (secondary, prespecified as non-gating)

Against the original IEL-010 efficiency criterion:

- guarded / EIG = 645.3 / 106.2 = **6.08×** more learners (savings −507.6%,
  bootstrap 95% interval −745.0% to −357.7%).
- guarded / sign MI = 645.3 / 87.0 = **7.42×** more learners (savings −642.1%,
  interval −907.1% to −467.8%).

The guard's fixed direct-evidence floor dominates. IEL-010's 25% savings were
measured against unsafe methods; once safety is required, the methods that
achieve it are much more expensive. This is the efficiency/safety trade-off,
now measured rather than asserted.

---

## 8. Reproduction

Environment: Python 3.12.3, NumPy 2.3.5, SciPy 1.17.0,
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`.

```bash
cd research/iel011
python -m unittest -v test_core.py          # 15 tests
sha256sum -c PROTOCOL.sha256                # protocol frozen before run
python confirm.py                           # refuses to run on digest mismatch
```

Artifacts and digests:

- protocol digest `56e764311457dcdd1316a2a7bf5ef5560434f7cc8a1497f50bd9c605b72892b1`
- `core.py` `c2ffdd4a23690f77faedf7456e347dd29556246986c1e723a62c029a09d32a21`
- `scenarios.py` `cf03bc5f886122273f04165085ce13d3ea629d001649ac104a52d1d445e25285`
- `runner.py` `3906173627da77baa153f030ccfdb5077f803cd0183beaeeb6e98e9bc67a7e44`
- `confirm.py` `5bc6714f594239771793671743f5f5585c2329f92e84eb5f4455baf6050a1296`
- `results.json` full-file hash `2240461e02b4c7eaa980603f65561d92c2984f0f2e4affee07f7b19c35817dc3`
  (includes the wall-clock `elapsed` field, so it changes on every run)
- canonical results content, excluding `elapsed`,
  `b5cd0c1687a68d1e637416a2ee032af1ca66b827ce21997534081cbc8b25389d`
- wall time 74.5 s in the committed run (143.9 s on a loaded machine).

### Reporting correction (post-execution, no gate change)

The first artifact stored a Wilson interval computed as if the pooled 11.76%
were "1 wrong world out of 7". That is the wrong uncertainty for a mean over
seven *fixed* constructed worlds. It has been replaced by a finite-simulation
Monte Carlo interval for that mean (11.15–12.38%), with the between-world range
(0.00–82.33%) reported separately. The legacy field is retained in
`results.json` under an explicit name so the change is auditable. The point
estimate, the 5% threshold, the gate verdict (FAIL) and every per-world rate are
unchanged. This is a correction to how uncertainty is reported, not a re-run or
a goalpost move.

`confirm.py` checks the SHA-256 of the protocol file against `PROTOCOL.sha256`
and aborts on mismatch. The digest was committed in `1a80247` before Banks M/N,
S3–S7 and E1–E3 were ever executed.

---

## 9. Limitations

1. **Constructed worlds.** All 18 in-bank models and 7 misspecified mechanisms
   are invented. They test the decision procedure, not any real curriculum.
2. **One mechanism per scenario.** S5 is the only outcome-measure
   misspecification. MNAR missingness, unmeasured confounding, clustering and
   multi-site heterogeneity are not represented.
3. **The guard is not anytime-valid.** It is a fixed-n one-sided z diagnostic.
   Its error rates are measured here, not guaranteed. The 320-learner floor was
   justified by a power calculation for 12 pp contradictions; S5 shows this is
   inadequate for ~6 pp attenuated ones.
4. **Equal participant cost.** One learner-hour is treated as one unit; practice
   slots and delayed assessments are reported separately precisely because that
   assumption is false.
5. **G3 vacuity.** Because no comparator qualified, the efficiency-under-safety
   question is unanswered, not answered negatively.
6. **No human validation.** This study cannot raise the human-validation
   milestone. It is computational reproduction of a synthetic benchmark.

---

## 10. Main remaining issue and next question

The prioritized failure is a specific form of **outcome-measure
misspecification**: when missing delayed outcomes are scored as failures, a
contradiction guard built on the same scored outcome inherits the bias. The next
study should ask whether listwise deletion, MNAR handling, an *independently
measured* outcome, or a guard requiring positive agreement rather than
non-contradiction restores safety without making abstention universal. The S5
result does not establish that every guard on a shared outcome must fail.

Before that, the decisive open problem is no longer algorithmic. It is that the
benchmark has no method that is both accurate and safe under these conditions,
and that no real randomized educational data has been used. The next cycle
should prioritize an independent, human, randomized evaluation with an outcome
the analyst does not control, rather than another synthetic sweep.
