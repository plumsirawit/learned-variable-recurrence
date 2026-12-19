#!/bin/bash
# Re-run of the S16P dev search after the m4_search loader fix (19 Dec 07:3x), under the shared GPU lock.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python
$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --name rtok-search-S16P-rerun --hours 0.5 --isolated --sentinel-dir $PWD -- \
  env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok auto:/tmp/lvr-spongn/runs_m4/rtok_S16P_lr0.001
date > /tmp/lvr-spongn/runs_m4/RTOK_S16P_SEARCH_DONE
