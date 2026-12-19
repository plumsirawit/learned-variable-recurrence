#!/bin/bash
# R-tok stage 1 training (configs/rtok_s1.jsonl) once the dev_hv2 searches (incl. the atomic reruns) are done,
# so wall-clock searches keep the GPU to themselves. 3 trainings concurrently.
set -u
cd "$(dirname "$0")/.."
R=/tmp/lvr-spongn/runs_p2/dev_hv2
ok() { [ -e $R/$1/DONE ] && [ "$(cat $R/$1/results_*.jsonl 2>/dev/null | wc -l)" -ge 700 ]; }
until ok atomic_tg_atomic_v1 && ok atomic_p2C_atomic_lr0.0001 && [ -e $R/ALL_DONE ]; do sleep 60; done
LVR_RUNS=/tmp/lvr-spongn/runs_m4 /tmp/lvr-spongn/venv/bin/python scripts/run_queue_gpu.py configs/rtok_s1.jsonl \
  --script scripts/train_tacgen.py --maxj 3 --vram_frac 0.3
date > /tmp/lvr-spongn/runs_m4/RTOK_S1_DONE
