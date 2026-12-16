# Workbench v1 clean-room acceptance test

**Date:** 2026-12-15
**Revision:** `c8d1ce1` on `integration/research-workbench-v1`
**Purpose:** verify that a fresh clone plus a fresh virtual environment can run
the workbench without the author's local state, and that the recorded artifacts
agree.

## Environment

- Fresh clone: `/tmp/opencode/iel-cleanroom` (cloned from the local repository,
  not copied).
- Fresh virtual environment: `/tmp/opencode/cleanvenv`, created with
  `python3 -m venv`.
- Python 3.12.3; numpy 2.5.5; scipy 1.18.1; pandas 3.1.2; pyBKT 1.5.0.
- No environment variables pointing at repository state; E-TRIALS data supplied
  through `--data-dir /tmp/opencode/etria` (downloaded from OSF, hash-verified).

## Checks and observed results

| Check | Command | Observed |
|---|---|---|
| Acceptance script | `ETRIALS_DATA_DIR=… scripts/workbench_acceptance.sh <new-dir>` | exit 0 end to end |
| Test suite | `python -m unittest discover -s tests` | 26 tests, OK with and without `ETRIALS_DATA_DIR` set |
| Registry | `python -m workbench registry` | 12 entries (IEL-001–011 + ETRIALS-RETRO-1) |
| IEL-009 reproduction | `reproduce --experiment IEL-009` | `completed`; all six gates agree with archived `scored.json` |
| IEL-010 reproduction | `reproduce --experiment IEL-010` | `completed`; discovery accuracy/certificate pass, efficiency fails; H/L confirmation gates reproduce |
| IEL-011 reproduction | `reproduce --experiment IEL-011` | `completed`; every gate and per-world value identical; content hash `37b7233c…` matches after excluding environment versions |
| Human benchmark | `human --data-dir …` | 73 contrasts / 44 experiments; JSON identical to committed artifacts when `environment` is excluded; ridge 0.810 material sign accuracy |
| External learner | `learner-demo --learner pybkt` | 120 held-out predictions, accuracy 0.858, Brier 0.122 |
| Restricted data | `reproduce --experiment IEL-002` | exit 2, manifest status `blocked`; no synthetic substitute |
| Export | `export --run …/IEL-009` | package written with config, manifest, report, registry entry, README |
| Local interface | `serve --port 8999`, `GET /api/registry`, `POST /api/run` | 12 registry entries; POST ran IEL-009 to `completed` through the CLI |
| Compare | `compare …/IEL-010 …/etrials` | prints real gate/metric artifacts |

The complete sequence was rerun from a new clone at `c8d1ce1` with a fresh
virtual environment and `ETRIALS_DATA_DIR` set; `scripts/workbench_acceptance.sh`
exited 0. The script refuses to overwrite an existing output directory.

## Reproduced IEL-011 issue and correction

The first clean-room run reported `canonical_disagreement` even though every gate
and every per-world value matched. The content hash included the numpy/scipy
version dictionary, so a different but valid environment changed the digest. The
comparison now excludes `elapsed` and `versions` and reports both the scientific
content hash and the environment hash. After the correction the clean-room run
returned `completed` with the same content hash as the committed artifact.

This is a provenance bug, not a numerical disagreement. It is recorded rather
than silently fixed because "reproducible" must not depend on hiding environment
metadata.

## Interrupted execution

A SIGINT during IEL-011 left a run directory with the frozen config and partial
`work/` outputs. The workbench now writes a manifest with status `interrupted`
and hashes the partial files. It never labels the run completed, and a rerun into
the same directory is refused rather than overwriting evidence.

Observed: `status: interrupted`, manifest present, rerun exit 2 with
"existing runs are never overwritten".

## What this establishes

- The workbench installs and runs from a clean checkout with documented commands.
- IEL-009/010/011 execute and agree with their archived results on a different
  numpy/scipy patch level (IEL-011 scientific content identical).
- The human benchmark executes on the public archive and is deterministic for the
  recorded split and metrics.
- Missing dependencies and restricted data produce explicit blockers, not fake
  successes.
- Interrupted runs are recorded as incomplete.

## What this does not establish

- It is not an independent reproduction by an external researcher. The same
  maintainer performed it.
- It does not validate any model of children or any instructional intervention.
- It does not make the E-TRIALS benchmark prospective.
- It does not reproduce IEL-001/003 (pinned external TutorGym/Apprentice Learner
  environment absent) or IEL-002/004–008 (restricted data).
