#!/usr/bin/env bash
# Historical reproduction entry point for experiments whose sources live on
# other branches or in pinned external repositories.
#
# This script never downloads or fabricates data. If a pinned dependency is not
# present it exits 3 (blocked) with the exact requirement, rather than reporting
# a reproduction it did not perform.
set -u

EXPERIMENT="${1:-}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

blocked() {
  echo "BLOCKED: $1" >&2
  exit 3
}

case "$EXPERIMENT" in
  IEL-001)
    export PYTHONHASHSEED=0
    if [ ! -d "$REPO_ROOT/integrations/tutorgym" ]; then
      blocked "IEL-001 needs integrations/tutorgym from origin/research/experiment-001-retained-state (a293b39) and pinned TutorGym 772f5cdca5dd9b583696af10043de7ee8cdcd23e on PYTHONPATH."
    fi
    if ! python -c "import apprentice_learner" >/dev/null 2>&1; then
      blocked "IEL-001 needs Apprentice Learner (AL_Core/AL_Train) and IdentityOS 91ae328 installed in a Python 3.11 environment."
    fi
    ( cd "$REPO_ROOT" && python integrations/tutorgym/retention_experiment.py )
    ;;
  IEL-003)
    if [ ! -d "$REPO_ROOT/integrations/tutorgym" ]; then
      blocked "IEL-003 needs the paired Design/Adapter harness from origin/research/iel-002-003-fidelity-interventions (52084c4) plus pinned TutorGym and Apprentice Learner."
    fi
    if ! python -c "import apprentice_learner" >/dev/null 2>&1; then
      blocked "IEL-003 needs Apprentice Learner (AL_Core/AL_Train) and a Python 3.11 native environment."
    fi
    ( cd "$REPO_ROOT" && python -m unittest discover -s integrations/tutorgym -v )
    ;;
  IEL-002|IEL-004|IEL-005|IEL-006|IEL-007|IEL-008)
    blocked "$EXPERIMENT requires authorized ASSISTments restricted records that are not in this repository and must not be redistributed."
    ;;
  *)
    echo "usage: $0 IEL-001|IEL-003|IEL-002..IEL-008" >&2
    exit 2
    ;;
esac
