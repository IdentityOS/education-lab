# IEL-001: retained versus reset learner state
Protocol fixed before inspecting IEL-001 results, 2026-12-09.

## Consolidated benchmark evidence
Source revisions: PR #16 a870ce52c42fa986aa30dbf54d5e63f0f7d3f7b9; PR #17 1f5d74fc6f67ad48c15f6999d0f18c7ac01f6396.
- [Apprentice Learner report](../APPRENTICE_LEARNER_REPORT.md): genuine ModularAgent, 80 train/20 held-out demonstration: 20/95 accepted, all Done presses; 12-problem matched feedback pilot: 27/95 versus 20/95 demonstrations only. Zero-shot 0/95. These are canonical recorded-state replays, not unaided solutions. Fresh-interpreter continuation reproduced 28 proposals and a subsequent checkpoint; separate writer/reader matched eight proposals. Historical 2016 human-agreement cohorts and a matched IEL accuracy comparison were not reproduced. Some upstream tests timed out or failed due to missing dependencies.
- [TutorGym oracle job](https://github.com/IdentityOS/education-lab/actions/runs/48342787254): 42/42 legal steps, 33/33 math steps, nine invented problems. Oracle uses tutor demonstrations, not learner prediction.
- [TutorGym native job](https://github.com/IdentityOS/education-lab/actions/runs/48342787493): six training problems, 0/22 correct math steps; three held-out assessment problems, 2/11 correct math steps, 5/14 total correct, 0/3 complete without assistance. Nine wrong assessment proposals. Exact standalone/native traces and checkpoints, independent parent/sibling isolation; reopen in same interpreter. The assessment supplies legal actions after errors, so math-step scores are assisted-state diagnostics.
- [Previous failed CI](https://github.com/IdentityOS/education-lab/actions/runs/48189486422): unittest discovery imported adapter without NumPy. [Current CI](https://github.com/IdentityOS/education-lab/actions/runs/48330335284) installs adapter requirements and passes; this lightweight gate intentionally skips tests needing external artifacts. Native TutorGym has a separate passing full synthetic workflow. Older research PRs #1/#2/#4/#5/#6/#11 had no runs returned by the branch-specific Actions query; #10/#12/#13 have successful runs at their current heads. Absence of a run is not a pass. Do not merge stacked drafts automatically.

## Experimental question
Does retaining a trained checkpoint, rather than replacing it with the exact initial checkpoint, improve strict independent problem completion in this particular synthetic fraction task? This is a full-state ablation, not a test of IdentityOS versus another persistence technology, human learning, historical AL one-back, or the effects of a particular tutoring intervention.

## Protocol
Three paired runs with seed labels 2026, 2027, 2028. Each pair forks the same initial native identity twice, trains both on the same six invented problems with identical feedback, checks trace and checkpoint equality, resets one trained checkpoint to the original, and reopens the store. A never-trained parent is a negative control. Evaluate each of three disjoint invented problems separately from each saved checkpoint, with no updates or assistance; stop on the first wrong or missing proposal. Primary outcome: complete problems solved. Secondary: correct math steps before failure. A separate assisted-state diagnostic follows legal tutor demonstrations after errors, with no training. Assert reset matches never-trained and saved checkpoints do not change during evaluation. No positive performance threshold; null results are valid. Seeds may not produce distinct trajectories under the fixed learner configuration. Repeated tasks and model runs are not independent human observations; no inferential p-values or causal educational claims.

## Reproduction
Run the pinned synthetic-only GitHub Actions workflow IEL-001 retained versus reset; alternatively, use the isolated environment described in integrations/tutorgym/README.md and execute:
```sh
PYTHONHASHSEED=0 python integrations/tutorgym/retention_experiment.py
```
Set PYTHONPATH to the pinned TutorGym source. No human records, fitted checkpoints, paid inference or external tutor services. Workflow uploads aggregate JSON. A green workflow means protocol assertions passed, not that learning improved.

## Next gates
Independently review the protocol and limitations; expand held-out problems, learning configurations and seeds only in a separate protocol; acquire authorized human comparison data and historical presets with research partners. No claims of educational effectiveness without independent validation.

## Observed result (2026-12-09)
Verified aggregate JSON from [GitHub Actions run 48352040027](https://github.com/IdentityOS/education-lab/actions/runs/48352040027), code revision e189d20f6ccaf66c8cdc3c31bb3522c59fe4fe1e. Job completed successfully; the log contains the full aggregate JSON and the artifact upload passed.

| Condition | Strict problems solved (9) | Correct math steps before first failure | Assisted-state correct math steps (33) |
|---|---:|---:|---:|
| Retained trained checkpoint | 0 | 3 | 5 |
| Reset after matched training | 0 | 0 | 0 |
| Never trained | 0 | 0 | 0 |

Each seed (2026, 2027, 2028) had 0/3 strict solves in every arm, and retained versus reset accepted-math-prefix counts of 1 versus 0. The retained learner failed on its first action in six of nine assessment attempts and after one correct action in the remaining three. Reset and never-trained produced no proposal at the first action in all nine attempts. Assisted-state math scores for the retained arm were 2/11, 1/11 and 2/11. Training exposure traces and learned checkpoints matched within every pair before the reset; reset matched the exact initial checkpoint and the never-trained control. Assessments did not change saved checkpoints.

**Primary result: no observed improvement in independent problem completion.** The trained retained checkpoint supported a limited partial mathematical capability absent after full-state reset. This is evidence of checkpoint-dependent behavior, not mathematical mastery, uniquely valuable IdentityOS persistence, human learning or intervention effectiveness. The same three invented assessment tasks were repeated across seeds; the nine attempts are not nine independent tasks. Full reset includes RNG, making this an entire-checkpoint ablation, not isolation of one cognitive mechanism. No learning-time, generalization beyond this small task set, or delayed retention conclusion is supported.

The workflow was subsequently hardened to fail on pipeline errors and empty output at revision 3ddeeebe9014f35976b37d94405c288b8bb350e8; the experiment Python source is unchanged. [Hardened rerun](https://github.com/IdentityOS/education-lab/actions/runs/48352204902) was in progress when this result was written.
