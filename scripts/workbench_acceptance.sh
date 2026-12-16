#!/usr/bin/env bash
# Repeatable local acceptance test for the research workbench.
#
# Usage:
#   scripts/workbench_acceptance.sh [output-directory]
#
# Set ETRIALS_DATA_DIR (or pass it in the environment) to include the human
# benchmark. If it is unset the human step is skipped with a message; it is never
# replaced with fake data.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-/tmp/iel-workbench-acceptance}"
PY="${PYTHON:-python}"

cd "$REPO_ROOT"
echo "== repository: $REPO_ROOT"
echo "== commit: $(git rev-parse HEAD)"
echo "== output: $OUT"

if [ -e "$OUT" ]; then
  echo "refusing to overwrite $OUT; choose a new directory" >&2
  exit 2
fi
mkdir -p "$OUT"

echo "== unit tests"
"$PY" -m unittest discover -s tests -v

echo "== registry"
"$PY" -m workbench registry

echo "== reproductions"
for experiment in IEL-009 IEL-010 IEL-011; do
  "$PY" -m workbench reproduce --experiment "$experiment" --out "$OUT/$experiment"
done

echo "== restricted experiment must block"
set +e
"$PY" -m workbench reproduce --experiment IEL-002 --out "$OUT/IEL-002"
code=$?
set -e
if [ "$code" -ne 2 ]; then
  echo "expected exit 2 from a blocked experiment, got $code" >&2
  exit 1
fi
"$PY" - "$OUT/IEL-002/manifest.json" <<'PY'
import json, sys
status = json.load(open(sys.argv[1]))["status"]
assert status == "blocked", status
print("blocked as expected:", status)
PY

echo "== external learner"
"$PY" -m workbench learner-demo --learner pybkt

if [ -n "${ETRIALS_DATA_DIR:-}" ]; then
  echo "== human benchmark"
  "$PY" -m workbench human --data-dir "$ETRIALS_DATA_DIR" --out "$OUT/etrials"
else
  echo "== human benchmark skipped: set ETRIALS_DATA_DIR to a hash-verified E-TRIALS download"
fi

echo "== acceptance complete"
