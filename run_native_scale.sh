#!/usr/bin/env bash
# Reproduce the native v0.5 equivalence gate against real ASSISTments data.
#
# Requires:
#   * the ASSISTments 2009-2010 skill-builder CSV obtained from the original
#     source (never redistributed, never committed);
#   * an isolated virtualenv with the pinned IdentityOS SDK:
#       python -m venv .venv
#       .venv/bin/pip install -r requirements.txt
#       .venv/bin/pip install \
#         'identityos @ git+https://github.com/IdentityOS/IdentityOS.git@91ae328e69b3edf14491ac85c8e3b27ed5fd661f'
#
# Usage:
#   CSV=/path/to/skill_builder_data.csv ./run_native_scale.sh [profiles ...]
#
# Defaults to the documented 30 -> 100 -> 1024 ladder. Every stage is an
# independent process; a later stage does not reuse an earlier store.
set -euo pipefail

CSV="${CSV:?set CSV to the local skill_builder_data.csv path}"
OUTDIR="${OUTDIR:-/tmp/opencode/iel-native-runs}"
PYTHON="${PYTHON:-python}"
TIERS=("$@")
if [ ${#TIERS[@]} -eq 0 ]; then
  TIERS=(30 100 1024)
fi

mkdir -p "$OUTDIR"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1

for n in "${TIERS[@]}"; do
  root="$OUTDIR/p$n"
  if [ -e "$root" ] || [ -e "$root-result.json" ]; then
    echo "Existing run at $root; choose a fresh OUTDIR" >&2
    exit 1
  fi
  echo "=== native equivalence: $n profiles ==="
  "$PYTHON" native_equivalence.py \
    --csv "$CSV" \
    --profiles "$n" \
    --root "$root"
done
