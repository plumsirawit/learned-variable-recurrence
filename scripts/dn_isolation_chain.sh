#!/bin/bash
# Isolation: train 2x2 arms x seeds 17-19 (PAR concurrent on the one GPU), evaluate, analyze. Run under gpucoord.
cd "$(dirname "$0")/.."
PY=/tmp/lvr-spongn/venv/bin/python; ROOT=/tmp/lvr-spongn/runs_dn; PAR=${PAR:-4}
export OMP_NUM_THREADS=2
mapfile -t SPECS < configs/dn_isolation.jsonl
i=0
for sp in "${SPECS[@]}"; do
  name=$(echo "$sp" | $PY -c "import json,sys;print(json.load(sys.stdin)['name'])")
  if [ -e $ROOT/$name/weights.pt ]; then echo "skip $name"; continue; fi
  $PY scripts/dn_isolation.py train "$sp" > $ROOT/train_$name.log 2>&1 &
  i=$((i+1)); if [ $((i % PAR)) -eq 0 ]; then wait; fi
done
wait
for sp in "${SPECS[@]}"; do
  name=$(echo "$sp" | $PY -c "import json,sys;print(json.load(sys.stdin)['name'])")
  [ -e $ROOT/$name/weights.pt ] || { echo "MISSING $name"; continue; }
  [ -e $ROOT/$name/eval.json ] || $PY scripts/dn_isolation.py eval $ROOT/$name > $ROOT/eval_$name.log 2>&1 &
done
wait
$PY scripts/dn_isolation.py analyze > $ROOT/analyze_iso.log 2>&1
touch $ROOT/ISO_DONE
