# IEL Research Workbench v2: local-first extensible platform

**Status:** research-preview implementation on branch
`research/research-platform-expansion-2026-12-16`. It expands the v1
workbench; it does not merge it to `main`, deploy any service, contact any
researcher or promote readiness.

## What was added

- **Extensible research interface** (`workbench/extensions.py`,
  `workbench/plugins/`): versioned plugin contract, built-in A/B/C practice
  plugin, environment-path and entry-point discovery, explicit validation and
  visible discovery errors. An external plugin can add an experiment without
  editing core execution code.
- **Native persistent synthetic populations** (`workbench/population.py`,
  `workbench/learners/practice.py`, `workbench/native.py`): paired synthetic
  learners stored as snapshots through the pinned IdentityOS
  `JSONFileBackend` at commit `9e12b149b76a5c1ee57c694e3d5571194f2c56a6`.
  Supports virtual time, practice, assessment, checkpoints, restore, forks,
  batch commits, manifest content hashes and repair of a damaged `latest`
  alias (without inventing missing snapshots).
- **Frozen synthetic demonstration** (`research/synthetic-abc-practice/`):
  massed practice (A), spaced practice (B) and no-practice control (C) forked
  from the same synthetic learner seed. Outcomes are immediate target,
  delayed target, delayed transfer and practice-item/active-tick cost.
- **Durable jobs, recovery and evidence** (`workbench/lab.py`,
  `workbench/worker.py`, `workbench/runs.py`): each run is a separate Python
  subprocess under a job directory; structured JSONL progress logs; SIGINT
  cancellation; restart recovery marks vanished workers `interrupted`; hash
  verification; reproduction-package export; paired reproduction comparison;
  scientific diff between any two runs.
- **Local-first browser interface** (`workbench/server.py`,
  `workbench/static/index.html`): experiment wizard, draft edit, freeze,
  development/confirmation launch, live progress/logs, cancel, uncertainty and
  cost display, failed-gate display, verification, export, reproduction and
  comparison. Self-contained HTML/CSS/JS with no external requests.
- **Installation and environment** (`pyproject.toml`, `scripts/install.sh`,
  `scripts/start_workbench.sh`, `Dockerfile`, `docker-compose.yml`).

## Install and start

From a checkout on Linux/macOS with Python 3.10+ and git:

```sh
scripts/install.sh
~/.local/bin/iel-workbench-serve
# open http://127.0.0.1:8765
```

`install.sh` creates an isolated virtual environment under
`~/.local/share/iel-workbench/venv`, installs the package, clones the pinned
IdentityOS SDK into `~/.local/share/iel-workbench/IdentityOS` (or verifies
`IEL_NATIVE_SDK_DIR`), and writes launchers in `~/.local/bin`. It never reads
or writes a production identity store. Data lives under
`~/.local/share/iel-workbench/data` unless `IEL_WORKBENCH_HOME` is set.

From a checkout with the pinned SDK already available:

```sh
IEL_NATIVE_SDK_DIR=/path/to/pinned/IdentityOS scripts/start_workbench.sh
```

Docker (build clones the pinned SDK commit):

```sh
docker compose up --build
# open http://127.0.0.1:8765; job/experiment state persists in the named volume
```

## CLI commands added in v2

```sh
python -m workbench extensions
python -m workbench lab-new --plugin abc-practice --study-id SYNTH-ABC-1 \
  --title "Synthetic A/B/C practice" --options '{"development_size":8,"confirmation_size":8}'
python -m workbench lab-freeze --experiment <experiment-id>
python -m workbench lab-run --experiment <experiment-id> --split confirmation
python -m workbench lab-jobs
python -m workbench lab-inspect --job <job-id>
python -m workbench lab-cancel --job <job-id>
python -m workbench lab-verify --job <job-id>
python -m workbench lab-export --job <job-id>
python -m workbench lab-reproduce --job <job-id>
python -m workbench lab-compare <job-a> <job-b>
```

`lab-new`, `lab-freeze`, `lab-run` and `lab-export` accept `--home <dir>` to
isolate data; the browser server accepts `--home`. Existing v1 commands
(`registry`, `run`, `reproduce`, `export`, `verify`, `human`, `learner-demo`)
remain available for the archived experiments.

## Workflow and invariants

1. Create an experiment draft from a plugin. Options are validated by the
   plugin; no output is generated yet.
2. Freeze the protocol. Frozen JSON, `protocol.sha256`, code hashes and the
   pinned native SDK commit are recorded. Draft edits and re-freeze are
   refused afterwards.
3. Start a development or confirmation job. Execution is refused until the
   protocol is frozen; confirmation uses a disjoint seed range.
4. The worker validates the frozen protocol hash, code hashes and SDK commit,
   runs the plugin into the job's own population store, streams progress, then
   writes `results.json`, `report.md` and `manifest.json` with hashes of all
   artifacts except the mutable `job.json`.
5. Inspect live logs and results. Interrupted or failed jobs are never labelled
   completed. A new run uses a new job directory; previous evidence is kept.
6. Verify integrity. Export is refused when verification fails.
7. Reproduce creates a fresh job from the same frozen protocol; on completion
   it compares scientific content excluding environment versions, wall time,
   store path, timestamp and job ID. Any differing section is reported as a
   disagreement.
8. Compare any two completed runs with the same scientific-content rule.

## Frozen synthetic demonstration results

Protocol file SHA-256:
`bd3d90004c894de34bd76475d3cd8258d9a9cdc479b6ac7c51b9c6ac30cf655f`.
Canonical protocol hash:
`34a1f1462317de567ba7a833a975dc7995056a349ef25111cf3c9424c625250c`.
Evidence class: **synthetic known-truth platform demonstration**; not human
validation. Development used seeds 1100–1179 (n=80); confirmation used a
separate range 5000–5159 (n=160).

Confirmation delayed-target results (observed diff, known-truth expected diff,
paired learner bootstrap 95% CI):

| Contrast | Observed | Truth | 95% CI |
|---|---:|---:|---|
| B−A (spaced − massed) | 0.0492 | 0.0530 | [0.0383, 0.0602] |
| B−C (spaced − control) | 0.1570 | 0.1481 | [0.1383, 0.1773] |
| A−C (massed − control) | 0.1078 | 0.0951 | [0.0914, 0.1258] |

All five prespecified confirmation gates passed in this run:
G1 truth tolerance, G2 primary delayed CI lower bound, G3 immediate/delayed
sign crossover, G4 exact cost accounting, and G5 misspecification detection.
For B−C delayed target the naive independent-item CI was 1.641× wider than the
paired learner CI (threshold >1.25), immediate-as-delayed absolute error was
0.0699 (threshold ≥0.02) and delayed-as-transfer error was 0.0834 (threshold
≥0.02). Costs were exactly 8, 8 and 0 practice items (and 1, 4, 0 active ticks)
for A, B and C.

Passing these gates means the pipeline recovered its own synthetic
known-truth parameters with honest uncertainty; it does not validate any
instructional claim about children. Small-sample confirmation runs (shown in
the browser test with 6 seeds) deliberately fail G1/G3 because of sampling
noise; the UI displays those failures and the protocol is not re-tuned.

## Evidence boundaries

- Synthetic learners are deterministic finite-state simulations, not models of
  children or classroom interventions.
- A same-machine reproduction is execution evidence, not external independent
  reproduction. No external researcher has reproduced this platform yet.
- The E-TRIALS retrospective benchmark remains class A; it is not prospective
  validation and is not compared with the synthetic demo.
- IEL-001/003 remain blocked on pinned TutorGym/Apprentice Learner environments;
  IEL-002/004–008 remain blocked on restricted ASSISTments data. No restricted
  student data or production identities were accessed.
- The official readiness tracker remains **5/8 administrative, 3/8 strict,
  1/8 fully achieved**. No readiness promotion follows from platform tooling.
