# Workbench v1 handoff

**Prepared:** 2026-12-15
**Branch:** `integration/research-workbench-v1`
**Pull request:** #38, draft, stacked.
**Merge order:** #35 (IEL-010) → #37 (IEL-011) → #38 (workbench).

Do not merge #38 before its base. Do not force-push or rewrite the research
branches. Main is not a release of all experiments.

## What Arsène can do immediately

```sh
git clone https://github.com/IdentityOS/education-lab
cd education-lab
git switch integration/research-workbench-v1
python -m venv .venv && . .venv/bin/activate
python -m pip install -r workbench/requirements-optional.txt
python -m unittest discover -s tests -v
python -m workbench registry
python -m workbench reproduce --experiment IEL-011 --out /tmp/iel011
python -m workbench learner-demo --learner pybkt
```

For the human benchmark, obtain the four files from <https://osf.io/59shv/> into
one directory and run:

```sh
python -m workbench human --data-dir /path/to/etrials --out /tmp/etrials
```

The run verifies the frozen hashes and writes only experiment-level aggregates.
Do not commit the raw files and do not send them to collaborators.

## Decisions taken

1. **No readiness promotion.** Still 5/8 administrative, 3/8 strict, 1/8 fully
   achieved. Tooling is not human validation.
2. **IEL-009/010/011 are reproducible by one command** in a fresh environment.
   IEL-011's content comparison excludes environment versions, which are recorded
   separately.
3. **IEL-001/003 are blocked, not faked.** They need pinned TutorGym/Apprentice
   Learner and a Python 3.11 native environment.
4. **IEL-002/004–008 stay blocked** on restricted ASSISTments records.
5. **E-TRIALS is evidence class A.** Retrospective, public since 2021, aggregate
   feasibility effects were inspected before the protocol was frozen. It is not
   prospective validation and not a classroom claim.
6. **No comparison between IEL-011 and E-TRIALS.** They answer different
   questions; forcing a comparison would create a misleading headline.
7. **pyBKT is an integration test**, not a validated model of children.
8. **Model Human Learners remains the unresolved comparator.** No verified
   public implementation was available; none was fabricated.
9. **Restricted experiments and interrupted runs get explicit statuses**; existing
   run directories are never overwritten.
10. **General CI now runs the nested experiment tests** and a dedicated workbench
    workflow reruns the three synthetic experiments and the external adapter.

## What is still not true

- No independent human validation, no custodian, no frozen human predictions.
- No external researcher has reproduced the tooling.
- No partnership, pilot, student access or data-access agreement; the Alpha visit
  on 2027-03-04 is a listening meeting.
- The human benchmark has one convenience archive, a 27-contrast test set and
  metadata features that may encode label conventions.
- The benchmark's 0.810 material sign accuracy is not a forecast for a new
  experiment or a new population.

## Questions for review

1. Should the registry's R1 label be reserved for synthetic known-truth
   experiments, with a separate label for executed retrospective benchmarks?
2. Is the 2% materiality threshold on the normalized learning scale defensible, or
   should the benchmark report only rank-based metrics?
3. Is a held-out later time period available in the archive's metadata, so a
   genuinely prospective-in-time split can replace the random experiment split?
4. What shared prediction task would make Model Human Learners a fair comparator?
5. Should the workbench expose a stable JSON schema and version it before any
   external contributor writes an adapter?
6. Who is authorized to merge #35/#37/#38, and on what review evidence?

## Annual target reconciliation

| Target | Before workbench v1 | After workbench v1 | Status |
|---|---|---|---|
| 10 documented reproducible experiments | 11 documented, 3 verified | 11 documented, 3 verified (one command each) | Reproducible target not met |
| 5 active collaborations | 0 | 0 | Not met |
| 2 manuscripts prepared/submitted | 0 | 0 | Not met |
| 1 independently reviewed institutional pilot plan | 0 | 0 | Not met |
| 1 external funding source pursued | 0 | 0 | Not met |
| 1 independent researcher able to run the tooling | 0 | 0 (clean-room by maintainer only) | Not met |

Additional evidence, not target progress: one retrospective human-data benchmark
executed over 44 externally run experiments; one external learner adapter
executed. Neither counts as an IEL intervention with human outcomes.
