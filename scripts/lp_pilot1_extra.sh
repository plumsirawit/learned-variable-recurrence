#!/bin/bash
# Learning pilot 1, spec §13 (exploratory ALL-0.3U control) + §4 descriptive lp_nll per fit, then the §13 search.
# One gpucoord ticket per step. Run inside tmux lvr-jobs from the repo root.
set -u
cd /home/c/spongn/Documents/learned-variable-recurrence
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/tmp/lvr-spongn/venv/bin/python; L=/tmp/lvr-spongn/learnpilots; GC=/tmp/lvr-spongn/coordination/gpucoord.py
C='"track":"auto","warmup":1000,"eval_every":5000,"goal_max":1200,"device":"cuda","vram_frac":0.9,"d":640,"h":10,"ffn":2816,"loop":{"pre":1,"core":2,"coda":1,"r":3,"ln":true},"lr":3e-4,"compile":true,"apps_per_mb":16,"mb_sort":4'
cap() { python3 -c "
import json; g=sum(json.loads(l)['gpu_h'] for l in open('$GC'.replace('gpucoord.py','usage.jsonl')) if json.loads(l)['name'].startswith('lp1'))
print(round(g,3)); import sys; sys.exit(0 if g + $1 <= 20 else 1)"; }
for S in 1 2; do N=lp1_all03_s$S
  [ -f $L/runs/$N/weights.pt ] && { echo "skip $N"; continue; }
  cap 3.5 || { echo "$(date -Is) ABORT: cap"; exit 4; }
  echo "$(date -Is) start $N"
  python3 $GC run --agent claude --name $N --hours 1.0 -- $PY scripts/lp_train.py \
    "{\"name\":\"$N\",\"seed\":$S,\"view\":\"all\",\"bs\":64,\"steps\":17944,$C}" > $L/$N.log 2>&1
  [ -f $L/runs/$N/weights.pt ] && [ -f $L/runs/$N/result.json ] || { echo "$(date -Is) ABORT: $N no outputs"; exit 3; }
  sha256sum $L/runs/$N/weights.pt; echo "$(date -Is) done $N"
done
mkdir -p $L/diag1
cap 2.5 || { echo "$(date -Is) ABORT: cap"; exit 4; }
python3 $GC run --agent claude --name lp1-nll --hours 0.5 -- bash -c "for R in lp1_all_s1 lp1_all_s2 lp1_atomm_s1 lp1_atomm_s2 lp1_atom4p_s1 lp1_atom4p_s2 lp1_all03_s1 lp1_all03_s2; do $PY scripts/lp_nll.py $L/runs/\$R 3 > $L/diag1/\$R.json 2> $L/diag1/\$R.err; done"
echo "$(date -Is) lp_nll done"
cap 2.2 || { echo "$(date -Is) ABORT: cap"; exit 4; }
RUNS="lp1_all03_s1 lp1_all03_s2" python3 $GC run --agent claude --name lp1-search-03 --hours 2.5 -- scripts/lp_pilot1_search.sh
echo "$(date -Is) §13 search exit $?"
