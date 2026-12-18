#!/usr/bin/env bash
# One-command local startup from a checkout. Uses an existing virtualenv
# (IEL_PYTHON or ./.venv/bin/python) and the pinned SDK checkout.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${IEL_PYTHON:-${REPO_ROOT}/.venv/bin/python}"
if [ ! -x "$PY" ]; then
  PY="${IEL_PYTHON:-python3}"
fi
SDK="${IEL_NATIVE_SDK_DIR:-$HOME/.local/share/iel-workbench/IdentityOS}"
if [ ! -d "$SDK" ] && [ -d "$HOME/.local/share/iel-workbench/IdentityOS" ]; then
  SDK="$HOME/.local/share/iel-workbench/IdentityOS"
fi
export IEL_NATIVE_SDK_DIR="$SDK"
export IEL_WORKBENCH_HOME="${IEL_WORKBENCH_HOME:-$HOME/.local/share/iel-workbench/data}"
export PYTHONPATH="$REPO_ROOT:$SDK${PYTHONPATH:+:$PYTHONPATH}"
HOST="${IEL_HOST:-127.0.0.1}"
PORT="${IEL_PORT:-8765}"
echo "Starting IEL Research Workbench at http://$HOST:$PORT"
echo "Data home: $IEL_WORKBENCH_HOME"
exec "$PY" -m workbench serve --host "$HOST" --port "$PORT"
