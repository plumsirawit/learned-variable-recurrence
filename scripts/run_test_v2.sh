#!/bin/bash
# One-time final evaluation of all finished v2-A runs on the sealed test splits (protocol v2: opened once).
cd "$(dirname "$0")/.."
PY=/tmp/lvr-spongn/venv/bin/python; MAXJ=${MAXJ:-6}
for f in reports/v2_runs/v2A_*.json; do
  name=$(basename $f .json)
  [ -f reports/v2_test/$name.json ] && continue
  while [ $(pgrep -u "$USER" -fc "eval_test") -ge $MAXJ ]; do sleep 10; done
  spec=$(python3 -c "import json;d=json.load(open('$f'))['spec'];d['eval_test']=True;d['threads']=4;print(json.dumps(d))")
  ( LVR_OPEN_TEST=1 CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=4 nice -n 15 ionice -c 3 $PY scripts/train_v2.py "$spec" > /tmp/lvr-spongn/runs_v2/$name.test.out 2>&1; echo "$(date '+%F %T') test $name rc=$?" ) &
  sleep 2
done
wait; echo "$(date '+%F %T') all test evals done"
