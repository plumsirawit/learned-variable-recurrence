#!/bin/bash
# Learning pilot 1 (spec reports/science_v2/programme_c/learning_pilot1_atomic_spec.md): the 6 fits, one at a time,
# one gpucoord ticket each. Aborts on a missing output or when training GPU-h exceed 12 (spec §5/§6).
# Run inside tmux lvr-jobs from the repo root: scripts/lp_pilot1_train.sh
set -u
cd /home/c/spongn/Documents/learned-variable-recurrence
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/tmp/lvr-spongn/venv/bin/python; L=/tmp/lvr-spongn/learnpilots; GC=/tmp/lvr-spongn/coordination/gpucoord.py
C='"track":"auto","warmup":1000,"eval_every":5000,"goal_max":1200,"device":"cuda","vram_frac":0.9,"d":640,"h":10,"ffn":2816,"loop":{"pre":1,"core":2,"coda":1,"r":3,"ln":true},"lr":3e-4,"compile":true,"apps_per_mb":16,"mb_sort":4'
fit() {  # name seed view bs steps hours
  local N=$1
  if [ -f $L/runs/$N/weights.pt ] && [ -f $L/runs/$N/result.json ]; then echo "skip $N (done)"; return 0; fi
  echo "$(date -Is) start $N"
  python3 $GC run --agent claude --name $N --hours $6 -- $PY scripts/lp_train.py \
    "{\"name\":\"$N\",\"seed\":$2,\"view\":\"$3\",\"bs\":$4,\"steps\":$5,$C}" > $L/$N.log 2>&1
  [ -f $L/runs/$N/weights.pt ] && [ -f $L/runs/$N/result.json ] || { echo "$(date -Is) ABORT: $N has no outputs"; exit 3; }
  sha256sum $L/runs/$N/weights.pt
  local G=$(python3 -c "
import json; print(sum(json.loads(l)['gpu_h'] for l in open('/tmp/lvr-spongn/coordination/usage.jsonl') if json.loads(l)['name'].startswith('lp1_')))")
  echo "$(date -Is) done $N; pilot-1 training GPU-h so far $G"
  python3 -c "import sys; sys.exit(0 if $G <= 12 else 1)" || { echo "ABORT: training GPU-h $G > 12 (cap check)"; exit 4; }
}
fit lp1_all_s1    1 all  64 59852 3.5
fit lp1_all_s2    2 all  64 59852 3.5
fit lp1_atomm_s1  1 atom 61 59852 3.5
fit lp1_atomm_s2  2 atom 61 59852 3.5
fit lp1_atom4p_s1 1 atom 64 17944 1.5
fit lp1_atom4p_s2 2 atom 64 17944 1.5
echo "$(date -Is) ALL FITS DONE"
