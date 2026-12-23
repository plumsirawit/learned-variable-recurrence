#!/bin/bash
# B2 replication chain (B2_replication_prereg.md): D4 base seed 3 -> 4 fine-tunes -> 8 evaluations. Tickets b2r-*.
# Hard stop: b2r-* total <= 10 GPU-h. Writes /tmp/lvr-spongn/runs_b2/rep/REP_DONE | REP_FAILED | REP_STOPPED.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; M=/tmp/lvr-spongn/runs_m4; FT=/tmp/lvr-spongn/runs_b2/ft; E=/tmp/lvr-spongn/runs_b2/extract_main
R=/tmp/lvr-spongn/runs_b2/rep; mkdir -p $R $FT/logs_rep
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
fail() { date > $R/REP_FAILED; echo "$1" | mail -s "[LVR-Claude-swart] B2 replication FAILED" work@sirawit.space; exit 1; }
guard() { python3 -c "
import json; t=sum(d.get('gpu_h',0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl')) if d['agent']=='claude' and d['name'].startswith('b2r-'))
raise SystemExit(0 if t + $1 <= 10.0 else 1)" || { date > $R/REP_STOPPED; echo "b2r at hard stop" | mail -s "[LVR-Claude-swart] B2 replication STOPPED" work@sirawit.space; exit 0; }; }
B=$M/sv2c0_D4_lr0.001_s3
if [ ! -e $B/weights.pt ]; then
  guard 2.0
  $G --name b2r-base-s3 --hours 2.5 -- $PY scripts/train_tacgen.py '{"seed": 3, "track": "auto", "steps": 30000, "bs": 64, "warmup": 1000, "eval_every": 5000, "goal_max": 1200, "device": "cuda", "threads": 2, "vram_frac": 0.3, "L": 4, "lr": 0.001, "name": "sv2c0_D4_lr0.001_s3", "compile": true}' > $R/base_s3.log 2>&1
  [ -e $B/weights.pt ] || fail "base s3 training"
fi
spec() { local a=$1 x=""
  case $a in
    A)     x='"frac": {}' ;;
    Ax)    x="\"frac\": {\"extra\": 0.25}, \"files\": {\"extra\": \"$E/axh.jsonl.gz\"}" ;;
    Bsamp) x="\"frac\": {\"pos\": 0.25}, \"files\": {\"pos\": \"$E/pos.jsonl.gz\"}, \"pos_mode\": \"samp\", \"max_pos\": 8" ;;
    Bset)  x="\"frac\": {\"pos\": 0.25}, \"files\": {\"pos\": \"$E/pos.jsonl.gz\"}, \"pos_mode\": \"set\", \"max_pos\": 8" ;;
  esac
  echo "{\"name\": \"p1_${a}_s3_lr0.0001\", \"init\": \"$B\", \"seed\": 3, \"steps\": 3000, \"bs\": 64, \"lr\": 0.0001, \"warmup\": 100, \"eval_every\": 3000, $x}"; }
todo=""; for a in A Ax Bsamp Bset; do [ -e $FT/p1_${a}_s3_lr0.0001/weights.pt ] || todo="$todo $a"; done
if [ -n "$todo" ]; then
  guard 1.0
  for a in $todo; do spec $a; done > $R/ft_list.txt
  $G --name b2r-ft-s3 --hours 1.5 -- bash -c "cd $PWD; while read -r S; do n=\$(echo \"\$S\" | sed -E 's/.*\"name\": \"([^\"]+)\".*/\\1/'); PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 $PY scripts/b2_finetune.py \"\$S\" > $FT/logs_rep/\$n.log 2>&1 & done < $R/ft_list.txt; wait"
  for a in A Ax Bsamp Bset; do [ -e $FT/p1_${a}_s3_lr0.0001/weights.pt ] || fail "fine-tune $a s3"; done
fi
JOBS=(); for a in A Ax Bsamp Bset; do for sd in 11 12; do JOBS+=("p1_${a}_s3_sd${sd} $FT/p1_${a}_s3_lr0.0001 $sd"); done; done
EV=/tmp/lvr-spongn/runs_b2/eval; i=0
while [ $i -lt ${#JOBS[@]} ]; do
  batch=("${JOBS[@]:$i:3}"); i=$((i + 3)); todo=()
  for j in "${batch[@]}"; do set -- $j; [ -e $EV/$1/DONE ] || todo+=("$j"); done
  [ ${#todo[@]} = 0 ] && continue
  guard 1.6
  printf '%s\n' "${todo[@]}" > $R/batch_now.txt
  $G --name b2r-eval --hours 2.5 -- bash -c "cd $PWD; while read t p s; do NSH=20 OMP_NUM_THREADS=1 bash scripts/b2_eval_r.sh \$t \$p \$s & done < $R/batch_now.txt; wait"
  for j in "${todo[@]}"; do set -- $j; [ -e $EV/$1/DONE ] || { [ -e $EV/$1/FAILED ] && NSH=20 bash -c "echo repair"; fail "eval $1"; }; done
done
date > $R/REP_DONE
