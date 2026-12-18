#!/usr/bin/env bash
# Install the research platform into an isolated virtual environment and pin the
# native IdentityOS persistence layer. No production identity store is touched.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INSTALL_ROOT="${IEL_INSTALL_ROOT:-$HOME/.local/share/iel-workbench}"
VENV="$INSTALL_ROOT/venv"
SDK_DIR="${IEL_NATIVE_SDK_DIR:-$INSTALL_ROOT/IdentityOS}"
PINNED="9e12b149b76a5c1ee57c694e3d5571194f2c56a6"
BIN_DIR="${IEL_BIN_DIR:-$HOME/.local/bin}"
PY="${PYTHON:-python3}"

mkdir -p "$INSTALL_ROOT" "$BIN_DIR"
if [ ! -x "$VENV/bin/python" ]; then
  echo "== creating virtual environment: $VENV"
  "$PY" -m venv "$VENV"
fi
echo "== installing workbench package (editable from $REPO_ROOT)"
"$VENV/bin/python" -m pip install --upgrade pip >/dev/null
"$VENV/bin/python" -m pip install -e "$REPO_ROOT"

if [ -d "$SDK_DIR/.git" ]; then
  echo "== checking existing native SDK checkout: $SDK_DIR"
  actual="$(git -C "$SDK_DIR" rev-parse HEAD)"
  if [ "$actual" != "$PINNED" ]; then
    echo "native SDK at $SDK_DIR is $actual; expected pinned $PINNED" >&2
    echo "set IEL_NATIVE_SDK_DIR to a pinned checkout or remove $SDK_DIR" >&2
    exit 2
  fi
else
  echo "== cloning pinned IdentityOS SDK into $SDK_DIR"
  mkdir -p "$(dirname "$SDK_DIR")"
  git clone https://github.com/IdentityOS/IdentityOS.git "$SDK_DIR"
  git -C "$SDK_DIR" checkout --detach "$PINNED"
fi
actual="$(git -C "$SDK_DIR" rev-parse HEAD)"
if [ "$actual" != "$PINNED" ]; then
  echo "native SDK commit mismatch: $actual != $PINNED" >&2
  exit 2
fi

cat > "$BIN_DIR/iel-workbench" <<LAUNCH
#!/usr/bin/env bash
set -euo pipefail
export IEL_NATIVE_SDK_DIR="$SDK_DIR"
export IEL_WORKBENCH_HOME="\${IEL_WORKBENCH_HOME:-$INSTALL_ROOT/data}"
export PYTHONPATH="$REPO_ROOT:$SDK_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec "$VENV/bin/python" -m workbench "\$@"
LAUNCH
chmod +x "$BIN_DIR/iel-workbench"
cat > "$BIN_DIR/iel-workbench-serve" <<LAUNCH
#!/usr/bin/env bash
set -euo pipefail
exec "$BIN_DIR/iel-workbench" serve --host "\${IEL_HOST:-127.0.0.1}" --port "\${IEL_PORT:-8765}" "\$@"
LAUNCH
chmod +x "$BIN_DIR/iel-workbench-serve"

echo
echo "Installed IEL Research Workbench."
echo "  Launcher: $BIN_DIR/iel-workbench"
echo "  Start:    $BIN_DIR/iel-workbench-serve   (then open http://127.0.0.1:8765)"
echo "  Native:   $SDK_DIR @ $actual"
echo "  Data:     $INSTALL_ROOT/data (override with IEL_WORKBENCH_HOME)"
if ! echo ":$PATH:" | grep -q ":$BIN_DIR:"; then
  echo "Note: add $BIN_DIR to PATH to call iel-workbench directly."
fi
