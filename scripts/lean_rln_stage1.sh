#!/bin/bash
# Lean stage 1: train R-LN seeds 1 and 2 concurrently (one gpucoord ticket).
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; R=/tmp/lvr-spongn/runs_m4
while read -r S; do $PY scripts/train_tacgen.py "$S" > $R/$(echo "$S" | $PY -c "import json,sys;print(json.load(sys.stdin)['name'])").log 2>&1 & sleep 5; done < configs/lean_rln_stage1.jsonl
wait
for n in rln_s1_R_ln_lr0.001_s1 rln_s1_R_ln_lr0.001_s2; do [ -e $R/$n/result.json ] || { date > $R/RLN_S1_FAILED; exit 1; }; done
date > $R/RLN_S1_TRAINED
