#!/bin/bash
# Rerun atomic EI2 on dev_hv2 (crashed 20:45 on 18 Dec, same broken-Policy window) after R-tok stage-1 training
# frees the GPU (search isolation).
set -u
cd "$(dirname "$0")/.."
until [ -e /tmp/lvr-spongn/runs_m4/RTOK_S1_DONE ]; do sleep 120; done
STATES=prefix bash scripts/p2_dev.sh hv2 atomic:/tmp/lvr-spongn/runs_m4/p2EI2_atomic_lr0.0003
