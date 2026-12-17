# RM01 findings

Frozen source 69ce247290fbdad29eaf24a94e169a245a78cdda. [CI run 49984065560](https://github.com/IdentityOS/education-lab/actions/runs/49984065560), job 154071843281: two byte-identical runs; [artifact 17083193772](https://github.com/IdentityOS/education-lab/actions/runs/49984065560/artifacts/17083193772), ZIP SHA256 f579f0ac5ffe30a0db353e1936523bfbfade4090d5007f30f4ea9e6105499cff. Local JS execution matched logged counts. Synthetic only.

| Regime | Exact old accuracy | Reconstruct old accuracy | Reconstruct novel accuracy | Guarded novel accuracy | Guarded all-query wrong rate |
|---|---:|---:|---:|---:|---:|
| Stable |45.81%|98.81%|98.70%|37.54%|0%|
| Exceptions |45.81%|61.25%|27.18%|8.64%|3.28%|
| Changed |32.32%|69.17%|0%|0%|30.3733%|
| Ambiguous |15.42%|56.32%|53.70%|6.22%|0%|

G1 stable retained correctness PASS 4581/4581. G2 stable transfer improvement PASS 4935/5000 vs 0/5000. G3 FAIL: guarded wrong 4556/15000 under change, and stable transfer 1877/5000 below 50%. Every answered changed novel query is wrong for both reconstructive methods. No confidence calibration was measured. Three retained points are redundancy, not an independently held validation point; the protocol's wording about independent check should not be interpreted as held-out validation. The distance guard checks nearest observed point rather than an explicit hull distance. Frozen code is preserved.

Limitations: the 1000 seeds are reused across four conditions, so 4000 scenario trials are not 4000 independent learners; adjacent LCG seeds are not a validated population sample. Affine rules favor affine inference by design; direct retrieval and nearest value are weak transfer baselines, not existing IEL cognitive models or strong regression competitors. This demonstrates feasibility and failure under shift, not human memory, model superiority, or learning efficacy. No native IdentityOS persistence was exercised in RM01. Next: compare equal-information regression/rule inference and fresh evidence under change with predeclared query budgets; add native-vs-ordinary state parity; separately seek consented human delayed recall and novel transfer, with frozen predictions before outcome collection. No private participant data. No milestone change.
