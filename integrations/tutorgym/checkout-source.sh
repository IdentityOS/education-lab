#!/usr/bin/env bash
# Obtain only upstream implementation paths; no tutor datasets or logs.
set -euo pipefail
root="${1:?provide a new scratch directory}"
git clone --filter=blob:none --no-checkout https://github.com/Teachable-AI-Lab/tutor_gym.git "$root"
git -C "$root" sparse-checkout init --no-cone
git -C "$root" sparse-checkout set --no-cone \
  /LICENSE /tutorgym/__init__.py /tutorgym/shared.py /tutorgym/utils.py \
  /tutorgym/env_classes/__init__.py /tutorgym/env_classes/env_base.py \
  /tutorgym/env_classes/fsm_tutor.py /tutorgym/env_classes/CTAT/ \
  /tutorgym/env_classes/misc/fraction_arith/fractions.py /tutorgym/html_tools/
git -C "$root" checkout --detach 772f5cdca5dd9b583696af10043de7ee8cdcd23e
test "$(git -C "$root" rev-parse HEAD)" = "772f5cdca5dd9b583696af10043de7ee8cdcd23e"
