# Apprentice Learner fractions and native IdentityOS continuation

This draft evaluates a **conceptual replication** using the genuine upstream
`ModularAgent` and a separate research IdentityOS store. The historical
full-memory and one-back models were not reproduced. No educational records,
tutor-state exports, fitted checkpoints, or participant-level outputs are
included here.

## What the original experiment measured

[MacLellan, Harpstead, Patel and Koedinger (EDM 2016), §§2–3](https://files.eric.ed.gov/fulltext/ED592732.pdf)
ran one model per student under the same tutor and problem order. The two
variants differed in whether skill revision recalled all previous training
examples or only the preceding example. One-back was a change to recall during
skill revision, not a reset of learned skills after each problem. The
paper used BACON-style how search, Version Space where learning and FOIL when
learning. Results below are **published agreement with human binary
first-attempt correctness**, which includes agreement on incorrect attempts.

| Study | Tutor and order | Paired first attempts | Full memory | One-back |
|---|---|---:|---:|---:|
| Wiese fraction addition control | 24 students × 20 problems; explicit conversion even for equal denominators, LCM allowed, no conversion checkbox | 2,432 | 74.05% | 70.93% |
| Patel, Liu and Koedinger fraction arithmetic | 79 students × 48 problems; blocked vs interleaved; 10 same-denominator additions, 14 different-denominator additions and 24 multiplications; conversion checkbox, no LCM | 18,589 | 84.04% | 80.24% |

The paper plotted first-attempt error against per-field knowledge-component
exposure (separate blocked/interleaved curves in the second study). The
student-random-effect comparison favored one-back for addition and full
memory for arithmetic; raw agreement favored full memory in both.

### Artifact and licensing audit

| Source | Revision | Finding |
|---|---|---|
| [AL_Core](https://github.com/apprenticelearner/AL_Core) | `2fab6e57835b6eb3dfa8ced7b0e60379466bb90c` | MIT; genuine upstream rule induction, prediction, and feedback |
| [AL_Train](https://github.com/apprenticelearner/AL_Train) | `63e9a4d1a7c3b5a6add3c690b58117be7549832e` | MIT software; `examples/gt-frac.txt` is a tutor-state graph, not the two historical cohorts |
| [AL_Outerloop](https://github.com/apprenticelearner/AL_Outerloop) | `efca91672ced88904bd9941d81bdef9bd3505d20` | Package metadata declares MIT; standalone notice not located. CLI smoke check only |
| [Student_Modeling_Examples](https://github.com/apprenticelearner/Student_Modeling_Examples) | `c836e494a945415ad843a91abec887b4296091ce` | EDM2019 and AIED2020 materials; no blanket data redistribution grant located |
| [numbert](https://github.com/DannyWeitekamp/numbert) / [STAND](https://github.com/DannyWeitekamp/STAND) | `40b5e5d11a264b1daa5bf9b4954b7320c2f3785b` / `e5c990fba9becc38a8043f2a7b86fafb6c7fcbaf` | Both declare MIT in package metadata; standalone notices not located. No code vendored |
| [IdentityOS SDK](https://github.com/IdentityOS/IdentityOS) | `91ae328e69b3edf14491ac85c8e3b27ed5fd661f` | Apache-2.0; native identity and namespace storage |

`AL_Train/analysis/learning_curves.R` filters non-instructional fields,
applies participant-specific cleanup, and compares Human, No Pretraining,
Demonstrated Pretest, Estimated Fraction, and Estimated Whole Number. A local
aggregate inspection found 23,352 raw human rows from 117 distinct anonymous
participant keys, before these filters. This is not evidence of either
EDM 2016 cohort. The EDM2019 generator and AIED2020 `dt_pool.json` also
describe different training regimes. No exact authenticated mapping was
established from the two paper cohorts to dataset versions, tutor graphs,
student-specific order, aligned first-attempt and KC records, or runnable
historical model presets and one-back revision. No historical agreement, CI,
or learning curve was recomputed. One archival lead is
[AL_Core `935ea9e`](https://github.com/apprenticelearner/AL_Core/tree/935ea9e9f95dde3c0695fb23338c72b64a643cd2):
its `LogicalWhereWhenHow` defaults to FOIL when, MostSpecific where, and
`SimStudentHow`, which revisits earlier training examples. This candidate
does not establish the paper's exact Version Space configuration, one-back
implementation, or tutor and problem-order pairing. A code license is not a
data license; follow
[DATA_POLICY.md](DATA_POLICY.md) and applicable source terms before using any
local educational artifacts. See [MIT notices](apprentice_learner/UPSTREAM_NOTICES.md).

For a local copy that you are authorized to use, the raw-count provenance
check can be repeated without printing participant keys:

```bash
python3 - /local/AL_Train/analysis/human.txt <<'PY'
import csv
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle, delimiter="\t"))
print({"rows": len(rows), "participants": len({r["Anon Student Id"] for r in rows})})
PY
```

## Rerun the conceptual replication

From the education-lab checkout, on Linux with `git` and `uv`:

```bash
scratch=/path/to/new/scratch-directory
bash apprentice_learner/setup-reproduction.sh "$scratch"
python="$scratch/venv/bin/python"
gt="$scratch/AL_Train/examples/gt-frac.txt"
sha256sum "$gt"
# Expected: 4e57f241ee97ab97585654ae84d56ceae9da892f5b54c6471570c442e8d1c29b
PYTHONHASHSEED=0 AL_FRACTION_GT="$gt" "$python" -m pytest apprentice_learner/tests -q
PYTHONHASHSEED=0 "$python" -m apprentice_learner "$gt" "$scratch/full.json"
for teaching in demonstration feedback; do
    PYTHONHASHSEED=0 "$python" -m apprentice_learner "$gt" \
        "$scratch/$teaching.json" --train-limit 12 --teaching "$teaching"
done
```

The populated virtualenv used Python 3.11.18, NumPy 1.26.4, numba 0.58.1,
scikit-learn 1.9.1, SciPy 1.17.1, CRE 0.5.1 and CPU Torch 2.15.0. The setup
script reproduces the key pins and local compatibility edits; the transitive
dependency set is not locked. The headless install omits the upstream Django
server packages and numbert's IPython dependency; `uv pip check` lists these
five omissions. The `numbert` edit replaces the removed
`inspect.getargspec`; the AL_Core edit skips registering the `nb_object`
transform when `numbalizer` is absent. AL_Core at this revision disables
`numbalizer`, so the published-era or later `numba` configurations were not
run. This protocol uses the upstream `fo_planner` at depth 1, `stylus` state
constraints, fixed prior operators, decision-tree when learning,
`FastMostSpecific` where learning, and upstream utility ranking. It fixes
decision-tree tie randomness and tuple iteration order for restartability;
these are explicit adapter choices and can change top-ranked tied responses.
Cold startup can be substantially slower than the reported runs: a fresh
checkout and environment installed successfully, but a 180-second pilot
budget expired before fitting. An import traceback showed CRE/Numba compiling
on that path even though the experiment uses `fo_planner`.
After those compilation attempts and applying the final dependency pins, the
same fresh checkout and environment reproduced every aggregate metric of the
12-problem feedback pilot, excluding timing and memory fields. The successful
retry took 31.25 s and peaked at 511,724 KiB RSS; this is warm retry time, not
the total cold-start cost.

The graph has 976 states for 100 problems (36 different-denominator addition,
28 same-denominator addition, 36 multiplication). Each problem is split as a
unit, stratified by type with seed 0. The 480 canonical requests use the
**recorded state at each prefix**, including lock attributes. Each step scores
the top upstream response against the canonical action and separately against
all legal graph actions at that prefix. A different legal step gets credit;
the next evaluation state still follows the canonical path. Action names are
the driver’s stylus convention. Demonstration trains the canonical action;
feedback scores the top proposed rule binding, rewards or penalizes it, and
demonstrates the canonical action if it was not proposed. The pilot compares
the same 12 training and 20 held-out problems, with no update on held-out
states. It is one seeded run, with no uncertainty estimate or human outcomes.

### Observed results

| Protocol | Online accepted before feedback | Held-out canonical / accepted | Error breakdown on held-out | Wall / peak RSS |
|---|---:|---:|---|---:|
| 80 training, demonstration | 70/385 | 20/95 / 20/95 | 75 wrong selection | 232.91 s / 516,308 KiB |
| 12 training, demonstration | 6/46 | 20/95 / 20/95 | 75 wrong selection | 59.62 s / 498,364 KiB |
| 12 training, feedback plus demonstration | 7/46 | 27/95 / 27/95 | 61 wrong selection, 7 wrong input | 59.44 s / 498,444 KiB |

Zero-shot was 0/95 in both. Held-out valid-action counts at within-problem
positions 1–8 were `0, 0, 13, 0, 0, 0, 0, 7` for demonstration and
`7, 0, 13, 0, 0, 0, 0, 7` for feedback. Denominators were `20, 20, 20, 7, 7,
7, 7, 7`; the late positions apply only to different-denominator addition.
Feedback acceptance by problem type was 14/56 different-denominator
addition, 6/18 same-denominator addition, and 7/21 multiplication; the
demonstration counts were 7/56, 6/18 and 7/21. These are step scores, not
complete problem solves. The exported online curve indexes exposures within
each problem-type/field pair. Neither pilot reached the descriptive threshold
of four correct steps in a rolling window of five within any pair. Seven
opportunities is not a general learning threshold.

The full demonstration run induced 61 rules; in-sample replay was 80/385,
and all 20 held-out successes were Done presses. Only the Done fields reached
four of five online (at 10, 8 and 5 exposures for different-denominator
addition, same-denominator addition and multiplication, respectively).

The earlier exploratory 81/19 run used value-only state transitions and a
raw top-1 check that mis-scored numeric Done inputs. Its 73% held-out
candidate coverage and 0% raw top-1 (560.6 s, 566,192 KiB) are diagnostic
observations only. The main report uses recorded states and separate canonical
and legal-action metrics.

### Upstream checks

- `AL_Core`: `timeout 150 python -m pytest apprentice/agents/cre_agents/tests -q`
  timed out (124); the targeted `test_state.py::test_flatten_featurize`
  retry also timed out at 120 s. `python -m pytest apprentice/working_memory/skills_test.py -q`
  failed at collection (`experta` missing, 9.30 s / 51,404 KiB).
  These target other upstream agent paths. The real `ModularAgent` executes
  throughout the fraction experiments and adapter tests.
- `STAND`: `python -m pytest -q` initially failed collection because
  `pytest-benchmark` was absent (222.28 s / 375,300 KiB). After installing it,
  `python -m pytest tests/test_akd.py -q` passed all five (41.71 s / 194,288 KiB).
- `AL_Train` and `AL_Outerloop`: `python -m pytest --collect-only -q`
  found no tests (12.25 and 3.39 s respectively). `AL_Train` launcher import
  works from its checkout. `python al_outerloop/server.py --help` works from
  the outer-loop checkout; module invocation fails on its `controllers`
  import. Browser/CTAT interactions were not exercised.

The recorded-state adapter suite passed 36 tests (237.46 s of pytest time;
530,172 KiB peak RSS). The strengthened mixed-feedback restart case also
passed in isolation (48.90 s of pytest time). After adding local write
serialization, all 11 native tests passed (78.98 s of pytest time), including
two writers attempting to commit from the same checkpoint.
In the same-process JSON round-trip, all 480 canonical predictions matched.
A fresh interpreter reproduced the 28 measured proposals and the checkpoint
produced by an additional demonstration, including after training with both
positive and negative feedback. In a separate local check, the
writer process exited before a reader started; the reader matched all eight
measured proposals and the checkpoint after a new demonstration. Two native forks shared a prefix,
gave equal checkpoints following identical further training, and committing
one left the persisted parent and sibling unchanged. Checks also covered stale
writes, schema, configuration, and checksum rejection. Continuation was
verified with `PYTHONHASHSEED=0`; changing Python or dependency versions is
outside this evidence.

## Native continuation and IEL comparison

The adapter uses `Identity.create`, `Identity.load`, and `JSONFileBackend`
with a dedicated marker and namespace `iel:apprentice_learner:1`. The JSON
checkpoint stores upstream rule IDs, expressions, bindings and planner prior
configuration, where matches, ordered when-example vectors and labels,
which-learner utility, last skill application, and each agent’s Python/NumPy
RNG. The responsible caller provides the current tutor state to every
operation; there is no persisted browser or external tutor session. The
dict vectorizer and fitted tree are reconstructed via the genuine upstream
pipeline and tagged sklearn version, with the same feature insertion order and
fixed classifier seed. Earlier refit and set reconstruction attempts changed
top-ranked responses across interpreters. The adapter uses no pickle/dill
checkpoint and rejects incompatible schemas. Checksums detect corruption;
they do not authenticate a checkpoint. Use with locally written research
state. A Linux advisory lock serializes commits for the same identity in a
local store, including the optional stale-write check. This does not establish
cross-host locking or crash-atomic initialization of an identity and its
namespace. Arbitrary AL agents, planners, alternative
learner components, host process RNG concurrency, one-back revision, and
unrecorded tutor working memory are outside the supported protocol.

IEL reference [`621ecf3`](https://github.com/IdentityOS/education-lab/blob/621ecf3b50811be4a569fd244d6514db93234d2b/learner_engine.py)
simulates joint correctness, latency, hints and attempts by sampling donor
events conditional on supplied skill/item and learner history. Its learner
stores counts, latest outcome and hint, and RNG; its fitted engine owns donor
pools separately. On an invented 40-event fixture, two reference learners
starting at the same checkpoint produced 8/8 identical joint events and equal
final checkpoints. This is an operational comparison with AL continuation,
not an accuracy contest. AL produces selection/action/value and supports
demonstration and explicit rule-application feedback; the IEL reference does
not have those outputs or training interfaces. A common binary first-attempt
endpoint would require independently matched cohort, item, skill exposure,
hint and correctness semantics, with tutor actions scored against the same
rubric. No matched fraction endpoint was established; no head-to-head
accuracy, learner generalization, or human intervention claim is supported.
