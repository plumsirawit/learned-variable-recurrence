#!/bin/bash
# After Goedel pass@8 finishes (GPU free), evaluate the six frozen P2 policies on dev800 with harness v2
# (prefix-environment start states), one policy at a time (search isolation). New experiment, not a revision of
# the P2 locked test. Output: /tmp/lvr-spongn/runs_p2/dev_hv2/.
set -u
cd "$(dirname "$0")/.."
while pgrep -u "$(id -un)" -f "[w]holeproof_eval.py" > /dev/null; do sleep 60; done
M=/tmp/lvr-spongn/runs_m4
STATES=prefix bash scripts/p2_dev.sh hv2 auto:$M/tg_auto_v1 auto:$M/p2C_auto_lr0.0003 auto:$M/p2EI2_auto_lr5e-05 \
  atomic:$M/tg_atomic_v1 atomic:$M/p2C_atomic_lr0.0001 atomic:$M/p2EI2_atomic_lr0.0003
