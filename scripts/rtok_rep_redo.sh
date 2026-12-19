#!/bin/bash
# Redo of S16P rep3 (14:48 OOM: 16 shards' cached allocator peaks filled the GPU; fixed by _sample_retry in m4_search).
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4
$G --name rtok-rep-redo-S16P-rep3 --hours 0.4 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok_rep3 auto:$R/rtok_S16P_lr0.001
[ -e /tmp/lvr-spongn/runs_p2/dev_rtok_rep3/auto_rtok_S16P_lr0.001/DONE ] && date > $R/RTOK_REDO_DONE || date > $R/RTOK_REDO_FAILED
