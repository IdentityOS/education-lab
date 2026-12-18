# Platform reproducibility, timing and resource notes (2026-12-16)

## Frozen demonstration artifacts

`research/synthetic-abc-practice/` contains:

- `protocol.json` and `protocol.sha256` — frozen before confirmation
  (file SHA-256 `bd3d90004c894de34bd76475d3cd8258d9a9cdc479b6ac7c51b9c6ac30cf655f`,
  canonical protocol SHA-256 `34a1f1462317de567ba7a833a975dc7995056a349ef25111cf3c9424c625250c`).
- `dev-results.json`, `report-development.md` — exploratory development split
  (seeds 1100–1179, n=80, no confirmation gates).
- `confirmation-results.json`, `report-confirmation.md` — separate
  confirmation split (seeds 5000–5159, n=160, five prespecified gates).
- All five confirmation gates passed; see [PLATFORM.md](PLATFORM.md) for the
  estimates and uncertainty. This is synthetic known-truth pipeline evidence.

Reproduce from the repository (requires the pinned SDK on `PYTHONPATH`; creates
new stores under a temporary directory):

```sh
PYTHONPATH=/path/to/IdentityOS:. python -m workbench.demos.abc_practice confirm \
  --protocol research/synthetic-abc-practice/protocol.json \
  --out /tmp/abc-confirmation-rerun.json \
  --store-root /tmp/abc-confirmation-store
```

The command refuses to overwrite an existing output and the protocol check
rejects changed scientific code.

## Workbench job-level reproduction

Any completed v2 job can be reproduced through the UI or:

```sh
python -m workbench lab-reproduce --job <job-id> --home <data-home>
```

The rerun compares `scientific_result_sha256` after removing only environment
versions, wall time, local store path, generated timestamp and job ID. Every
estimate, interval, gate, seed, model configuration and cost remains in the
comparison. A mismatch becomes job status `disagreement`.

## Measured runs on the development machine (2026-12-16)

Environment: Linux, Python 3.12.3 in `/tmp/opencode/ielvenv`, pinned IdentityOS
SDK `9e12b149b76a5c1ee57c694e3d5571194f2c56a6`, `OPENBLAS_NUM_THREADS=1`,
`OMP_NUM_THREADS=1`.

| Run | Observed |
|---|---|
| Development split (80 paired seeds, 320 persisted learners) | 20.7 s wall |
| Confirmation split (160 paired seeds, 640 persisted learners) | 46.3 s wall |
| Confirmation job-level rerun through `workbench.worker` | 53.15 s wall, 42.03 s user + 1.95 s system CPU, 82% CPU, 80,520 KB peak RSS; scientific hash `740f8d5c…` identical to committed `confirmation-results.json` |
| Unit tests (`unittest discover -s tests`, with SDK and jsonschema) | 55 tests: 54 OK, 1 skipped (Playwright not installed in project venv), ~37 s |
| Browser workflow (Playwright Chromium, 6-seed dev + confirmation + reproduce + export + compare) | 1 test OK in ~26 s; all steps passed; screenshots in `docs/workbench/screenshots/` |
| Validation package tests | 15 tests OK in ~0.1 s |
| `scripts/install.sh` into fresh root/venv with existing pinned SDK | exit 0; fresh venv installed numpy 2.5.5, scipy 1.18.1, jsonschema 4.26.0; launchers `iel-workbench` / `iel-workbench-serve` wrote; `iel-workbench extensions` listed `abc-practice`; `doctor` OK for repository, registry, Python, numpy, scipy (pandas/pyBKT optional and absent) |
| Docker image build (`docker build -t iel-workbench:test .`) | exit 0; image 673 MB; container `/api/health` reported `native.available: true` and pinned commit; `extensions` listed `abc-practice`; `lab-new` created a draft inside `/data` |

Small-study latency on this machine is recorded in
[`measurements-2026-12-16.json`](measurements-2026-12-16.json) (created draft
0.087 s, freeze 0.064 s, 6-seed development job 6.98 s, verify 0.039 s,
export 0.059 s, reproduction job 3.87 s, compare 0.030 s).

The workbench frontend is a single self-contained HTML document (no external
network dependencies). API/job state is plain JSON on disk; logs are
append-only JSONL; each study executes in a separate process so cancellation
and recovery do not depend on HTTP worker threads.

## Clean-room v2 acceptance (2026-12-16)

A fresh `git clone` of the committed branch at `132ac93` was installed into its
own virtual environment with the existing pinned SDK checkout:

```sh
git clone --branch research/research-platform-expansion-2026-12-16 <repo> /tmp/iel-v2-cleanroom
cd /tmp/iel-v2-cleanroom
IEL_INSTALL_ROOT=$PWD/install IEL_BIN_DIR=$PWD/bin \
  IEL_NATIVE_SDK_DIR=/path/to/pinned/IdentityOS scripts/install.sh
```

Observed:

| Check | Result |
|---|---|
| Install into fresh venv | exit 0; launchers written; native SDK commit verified |
| `bin/iel-workbench extensions` | lists `abc-practice` |
| `lab-new` → `lab-freeze` → `lab-run` (6 development seeds) | draft created, protocol frozen, job `completed` |
| `lab-verify` | `verified: true` |
| `lab-export` | package with README, manifest, protocol, protocol.sha256, report, results |
| `lab-reproduce` | `completed`; scientific hash match, no differing sections |
| `lab-compare` | `scientific_equal: true` |
| Unit tests in clean-room venv | 55 tests: 51 OK, 2 skipped (optional pyBKT/pandas; Playwright not in project venv) |
| Browser test (system Python + Playwright) | 1 test OK in ~22 s |

The CLI JSON payloads are parseable directly; `job_dir` is a JSON field rather
than trailing text. The clean-room run used only committed files, not the
author's working tree.

## Commands used for verification

```sh
PYTHONPATH=/path/to/IdentityOS:. python -m unittest discover -s tests -v
PYTHONPATH=/path/to/IdentityOS:. python -m unittest discover -s validation_package -v
PYTHONPATH=/path/to/IdentityOS:. python -m unittest discover -s tests -p test_ui_browser.py -v
python -m workbench extensions
python -m workbench lab-verify --job <id> --home <home>
python -m workbench lab-export --job <id> --home <home>
```

## Limits of this evidence

- Same-machine reruns and repository tests are execution evidence, not external
  independent reproduction.
- No external researcher has installed or reproduced the platform; no human
  validation, classroom effect or production deployment is claimed.
- The Docker image and install script depend on network access to clone the
  pinned IdentityOS SDK and install Python dependencies. If unavailable, the
  documented blocker is reported rather than replaced by fake results.
- Restricted datasets and production identity stores are never used.
