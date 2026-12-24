#!/bin/bash
# B2 replication addendum 1: arm C on training seed 3 (B2_replication_prereg.md, addendum 1).
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; M=/tmp/lvr-spongn/runs_m4; FT=/tmp/lvr-spongn/runs_b2/ft; E=/tmp/lvr-spongn/runs_b2/extract_main
R=/tmp/lvr-spongn/runs_b2/rep; EV=/tmp/lvr-spongn/runs_b2/eval
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
fail() { date > $R/REPC_FAILED; echo "$1" | mail -s "[LVR-Claude-swart] B2 replication C FAILED" work@sirawit.space; exit 1; }
guard() { python3 -c "
import json; t=sum(d.get('gpu_h',0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl')) if d['agent']=='claude' and d['name'].startswith('b2r-'))
raise SystemExit(0 if t + $1 <= 10.0 else 1)" || { date > $R/REPC_STOPPED; exit 0; }; }
N=p1_C_s3_lr0.0003
if [ ! -e $FT/$N/weights.pt ]; then
  guard 0.5
  S="{\"name\": \"$N\", \"init\": \"$M/sv2c0_D4_lr0.001_s3\", \"seed\": 3, \"steps\": 3000, \"bs\": 64, \"lr\": 0.0003, \"warmup\": 100, \"eval_every\": 3000, \"frac\": {\"extra\": 0.25}, \"files\": {\"extra\": \"$E/ei.jsonl.gz\"}}"
  $G --name b2r-ft-c-s3 --hours 1 -- env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 $PY scripts/b2_finetune.py "$S" > $FT/logs_rep/$N.log 2>&1
  [ -e $FT/$N/weights.pt ] || fail "fine-tune C s3"
fi
todo=""; for sd in 11 12; do [ -e $EV/p1_C_s3_sd$sd/DONE ] || todo="$todo $sd"; done
if [ -n "$todo" ]; then
  guard 1.2
  $G --name b2r-eval-c --hours 2 -- bash -c "cd $PWD; for sd in $todo; do NSH=20 OMP_NUM_THREADS=1 bash scripts/b2_eval_r.sh p1_C_s3_sd\$sd $FT/$N \$sd & done; wait"
  for sd in 11 12; do [ -e $EV/p1_C_s3_sd$sd/DONE ] || fail "eval C s3 sd$sd"; done
fi
date > $R/REPC_DONE
