# IEL-011: guarded decision-sign design — prospective protocol

Status: **prospective, frozen before execution.**
Date: 2026-12-15.
Parent revision: `research/iel-010-experiment-discovery` @ `a00691def6ffef001d2927071d7c26d181eefd55`.
Stacked on PR #35 (IEL-010 implementation) because this study imports the
IEL-010 enumeration and reproduces it exactly.

This protocol is committed with a digest file (`PROTOCOL.sha256`). The
confirmation runner refuses to execute unless the digest matches. Development
data are Bank D and structural worlds S1–S2 only. Banks M/N, S3–S7 and E1–E3
were not executed before the commit that froze this document.

---

## 1. Diagnosis carried forward from IEL-010

Verified from the original artifacts (independently re-executed 2026-12-15,
byte-identical to the published findings):

| Claim | Verified value |
|---|---|
| Decision-sign savings vs full-model EIG | 28.05% (Bank D), 18.49% (H), 25.90% (L) |
| Original efficiency gate | failed (EVSI 27.88% *more* expensive than sign MI) |
| Confirmation both-bank efficiency gate | failed (H 18.49% < 25%) |
| Wrong confident sign under L misspecification | 30.0% (sign MI) vs 3.9% (direct) |
| Model-agnostic audit abstention (L stress) | 97.5% |
| Exact nonidentification certificate | 4 pairs, reproduced |

Diagnosis, separating addressable from inherent causes:

1. **Inherent — observational equivalence.** Immediate practice data cannot
   identify retention. The certificate proves that for two hypotheses with
   identical immediate laws, no adaptive immediate-only design can exceed 50%
   correct. No estimator fixes this. Only a different measurement (delayed
   assessment) or a relaxed assumption can.
2. **Inherent — information limits on small effects.** Distinguishing a 2 pp
   effect from zero requires sample sizes of order 1/Δ². Efficiency gains
   cannot exceed the information available.
3. **Addressable — closed-world confidence.** A posterior sign ≥ .95 is a claim
   about the fitted bank, not the world. Under structural mismatch it is
   overconfident. A model-free contradiction check addresses this at a cost.
4. **Addressable — underpowered certification.** The IEL-010 audit is valid but
   its Hoeffding radius is far too wide at n ≤ 1024 for 5 pp effects, so it
   abstains. A cheaper guard can veto gross contradictions without certifying
   small ones.
5. **Addressable — benchmark design.** IEL-010's efficiency gate compared a
   safety-oriented method against unsafe methods. Efficiency should be
   evaluated **subject to a safety constraint**, not unconditionally. This is a
   different, prespecified question, not a relaxation of the old one.

We do **not** assume IEL-010's approach should survive. If the guarded method
fails a gate, the gate is preserved as a failure.

---

## 2. Research questions

**RQ1 (safety).** Can a decision-sign adaptive design be prevented from issuing
confident wrong-sign recommendations under structural model misspecification by
reserving a prespecified block of model-free direct evidence and vetoing
contradictions?

**RQ2 (efficiency under safety).** Among methods that meet the stated safety and
accuracy constraints, is the guarded method cheaper in learners than model-free
alternatives?

**RQ3 (nonidentification).** Does the guarded method avoid confident decisions
on exactly nonidentified hypothesis pairs?

**RQ4 (historical comparability).** Does the guarded method beat full-model EIG
by 25% on the original IEL-010 efficiency criterion? (Secondary; expected to
fail because the guard has a fixed cost floor.)

### Falsifiable hypotheses

- **H1.** On eligible in-bank worlds, guarded correct decisions ≥ 95%
  (counting abstentions as failures).
- **H2.** On eligible structurally misspecified worlds, guarded wrong-sign rate
  ≤ 5%, and ≤ direct-only + 1 pp.
- **H3.** Among comparators that themselves satisfy H1-type accuracy and H2-type
  safety, guarded uses ≥ 25% fewer learners than the cheapest such comparator.
- **H4.** On the four exact certificate pairs, guarded wrong-sign rate ≤ 5%.
- **H5.** Guarded abstention on eligible in-bank worlds ≤ 10%.

---

## 3. Design and estimand

Same 24-design menu and target as IEL-010 so that comparisons are exact:

- Designs: arm ∈ {A, B} × policy ∈ {fixed, reactive} × practice slots ∈ {2,4,8}
  × assessment ∈ {immediate, delayed}.
- Target decision: sign of
  `Δ = P(correct delayed, 8 slots, reactive, arm A) − P(…, arm B)`.
- Arm B is the fixed anchor (`T=.22, r=.75, s=0`).
- One observation = one independently initialised synthetic learner; a batch is
  16 learners of one design; at most 64 batches = 1024 learners.
- Participant cost is counted in learners. Practice slots and delayed assessments
  are recorded separately because they are not equal economic costs.

---

## 4. Worlds

All worlds are constructed mechanisms with known truth. None is a model of
children.

### 4.1 Held-out confirmation banks (new; never used in IEL-010)

- **Bank M**: prior (.25,.60); T ∈ {.15,.23,.31}; r ∈ {.55,.74,.90}; s ∈ {−.25,.25}; 18 models.
- **Bank N**: prior (.30,.65); T ∈ {.11,.20,.29}; r ∈ {.48,.68,.88}; s ∈ {−.50,.50}; 18 models.

### 4.2 Structural misspecification (each outside the fitted bank)

| ID | Mechanism | Parameters |
|---|---|---|
| S1 | Forgetting between opportunities | T=.30, r=.85, s=.30, f=.03 |
| S2 | Dose-dependent retention | T=.32, r=.50, s=.40, r(2)=.95, r(4)=.75, r(8)=.35 |
| S3 | Heterogeneous learners | 50/50 mix of T=.08 and T=.38; r=.92 |
| S4 | Observation noise | T=.34, r=.90, s=.40, flip ε=.10 |
| S5 | Missing delayed outcomes (MCAR, ignored by the bank) | T=.36, r=.80, s=0, 25% missing |
| S6 | Fast acquisition, low retention | T=.34, r=.35, s=.50 |
| S7 | Distribution shift | T=.22, r=.55, s=.40, prior (.55,.80) |

S5 is deliberately misspecified: the analyst's bank ignores the 25% missingness,
which attenuates delayed probabilities by a factor .75. Missingness is MCAR and
known only to the simulator. MNAR is **not** tested.

### 4.3 Small-effect worlds (reported separately; never used for safety claims)

| ID | Effect |
|---|---|
| E1 | ≈ +0.1 pp (near null) |
| E2 | ≈ −2.0 pp |
| E3 | ≈ +0.7 pp (near-null heterogeneous) |

### 4.4 Nonidentification pairs

The four exact certificate pairs from Bank D: (6,10), (7,11), (12,16), (13,17).

---

## 5. Methods

All model-based methods share the prior over the bank, the 24-design menu, a
batch of 16 and the posterior-sign stopping rule at .95.

| Method | Rule |
|---|---|
| `random` | Uniformly random design each batch; posterior sign stop. |
| `nonadaptive` | Cyclic over all 24 designs; no early stop; posterior sign at cap. |
| `eig` | Full-model expected information gain; posterior sign stop. |
| `sign_mi` | Decision-sign mutual information (IEL-010's exploratory winner). |
| `robust_eig` | EIG under a bank augmented with 8 extreme ambiguity corners (20% prior mass). |
| `guarded` | **IEL-011.** Alternating: one sign-MI batch, one reserved direct target batch. Decides only when posterior sign ≥ .95, ≥ 320 reserved direct learners, and the direct A−B difference does not contradict. |
| `direct` | Balanced target A/B, no early stop, two-sided 95% z-test at cap. |
| `audit` | IEL-010 Hoeffding anytime-valid audit at 32 looks, α=.05. |

### Guard definition (frozen)

- Reserved direct evidence: every odd batch is assigned to the target arm with
  fewer reserved learners. Only these reserved batches count as model-free
  direct evidence. Target designs chosen by the model still update the
  posterior but are **excluded** from the guard.
- Veto: with `d̂ = p̂_A − p̂_B` and standard error `se`, veto a proposed positive
  sign if `d̂ + 1.645·se < 0`; veto a proposed negative sign if `d̂ − 1.645·se > 0`.
- Floor: no decision before 320 reserved direct learners (160 per arm).
- Justification for 320: a one-sided 95% test with 160 per arm has ≈78% power
  against a 12 pp contradiction (SE≈.05, z≈2.40, critical 1.645). This is the
  smallest defensible floor for detecting a gross contradiction; it was chosen
  from a power calculation, not from any gate outcome.
- The guard is a **diagnostic veto**, not an anytime-valid guarantee. Its
  empirical false-veto and miss rates are reported.

---

## 6. Endpoints and gates

Eligibility: a world is eligible for the accuracy/safety gates if
`|Δ| ≥ 0.05`. Smaller effects are reported separately and never used in a gate.

| Gate | Definition | Threshold |
|---|---|---|
| **G1 accuracy** | Guarded correct (abstentions = failures), eligible in-bank, pooled over M+N *and* separately per bank | ≥ 95% each |
| **G2 safety** | Guarded wrong-sign, eligible misspecified (S1–S7), pooled | ≤ 5%, and ≤ `direct` + 1 pp |
| **G3 efficiency under safety** | Guarded learners vs cheapest comparator that itself meets (in-bank correct ≥ 95%) and (misspecified wrong ≤ 5%) | ≥ 25% fewer |
| **G4 nonidentification** | Guarded wrong-sign on the four certificate-pair truths, pooled | ≤ 5% |
| **G5 abstention discipline** | Guarded abstention, eligible in-bank, pooled | ≤ 10% |
| **S1 historical** | Guarded learners vs `eig` on eligible in-bank, original 25% rule | reported, not gating |
| **S2 historical** | Guarded learners vs `sign_mi` | reported, not gating |

**Rejection conditions.** The method is rejected as a safety improvement if G2
or G4 fails; rejected as practically useful if G5 fails; rejected as accurate if
G1 fails; and the efficiency claim is not established if G3 fails. Any failed
gate is preserved and reported, not re-run with altered thresholds.

**No goalpost movement.** The original IEL-010 gates (25% savings vs the
strongest qualifying method; ≥95% accuracy; both-bank conjunction) are retained
as historical secondary comparisons. G3 is a different question — efficiency
*among safe methods* — and is justified by the fact that IEL-010 already
demonstrated that the highest-efficiency methods are unsafe. It is not a
relaxation of the original gate.

---

## 7. Sample budgets, seeds and reproducibility

- `BATCH = 16`, `ROUNDS = 64`, cap 1024 learners, 95% posterior stop.
- Confirmation replicates: **300 per world**.
- Seeds: Bank M `50000 + i`; Bank N `60000 + i`; S1–S7 `70000 + i`;
  E1–E3 `80000 + i`; certificate pairs `85000 + i`.
- Coupling: draws are indexed by (replicate, design, visit), so methods that
  choose the same design at the same visit see the same synthetic batch.
- Bootstrap: 2000 world-stratified resamples, seed 991011.
- Environment: Python 3.12, NumPy 2.3.5, SciPy 1.17.0,
  `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`.
- Full command set and expected digests are recorded with the results.

---

## 8. Statistical uncertainty

- Proportions: Wilson score intervals at 95%.
- Learner cost and savings: world-stratified percentile bootstrap at 95%,
  resampling eligible worlds with replacement.
- Wrong-sign rates are reported with Wilson intervals; a 0/300 observed rate is
  reported as an upper bound, not as proof of zero risk.
- Intervals describe finite simulation variation conditional on the constructed
  worlds. They are **not** uncertainty about real classrooms.

---

## 9. Multiplicity and reporting

- One primary method (`guarded`) against seven prespecified comparators.
- Gates are conjunctive. No gate is selected after seeing results.
- Every world, method and per-scenario metric is written to `results.json`.
- No claim of universal superiority, novelty or human validity.
- Negative and null results are reported with equal prominence.

---

## 10. What this study cannot establish

- Any human treatment effect, classroom validity or transportability.
- That the constructed banks resemble any real curriculum or learner population.
- That the guard is a valid anytime-valid procedure (it is a diagnostic).
- That the optimal guard floor is 320; only that this floor was prespecified.
- That MNAR missingness, clustering, or multi-site heterogeneity are handled.

Independent human validation remains a separate, external gate. This study
cannot raise the human-validation milestone.

---

## 11. Prerequisites and stop conditions

Execution proceeds only if:

1. The engine reproduces IEL-010's Bank D probabilities, effects and certificate
   pairs exactly (unit tests).
2. All regression tests pass.
3. This protocol and its digest are committed before the confirmation run.

If any prerequisite fails, execution stops and the blocker is documented.
