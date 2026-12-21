#!/bin/bash
# After stage-1 training: CPU depth diagnostics for both R-LN seeds (dev only), then the frozen go-rule analysis.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; R=/tmp/lvr-spongn/runs_m4; O=/tmp/lvr-spongn/runs_m4/rln_diag
mkdir -p $O
while [ ! -e $R/RLN_S1_TRAINED ] && [ ! -e $R/RLN_S1_FAILED ]; do sleep 60; done
[ -e $R/RLN_S1_FAILED ] && exit 1
export CUDA_VISIBLE_DEVICES=""
for s in 1 2; do
  /usr/bin/time -f "rln-diag-s$s CPU user %U sys %S wall %e" -a -o /tmp/lvr-spongn/runs_dn/cpu_time.log \
    $PY scripts/sv2_r_depth_diag.py $R/rln_s1_R_ln_lr0.001_s$s $O/rln_s$s.json --threads 24 > $O/diag_s$s.log 2>&1 &
done
wait
$PY scripts/lean_rln_stage1_analyze.py > $O/analyze.log 2>&1
date > $R/RLN_S1_DONE
