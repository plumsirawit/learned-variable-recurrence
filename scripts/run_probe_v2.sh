#!/bin/bash
# Launch a batch of v2 learnability probes in parallel (one line of JSON spec per run) from a
# spec file:  ./scripts/run_probe_v2.sh configs/probe/batch1.jsonl
# 8 threads each, nice 15; owner-approved weekend cap 64 threads (8 runs). Sequential if other
# users' CPU load > 50% of the machine.
cd "$(dirname "$0")/.."
PY=/tmp/lvr-spongn/venv/bin/python
other=$(ps -eo user:32=,pcpu= | awk -v me="$USER" '$1!=me && $1!="root" {s+=$2} END {print int(s)}')
echo "$(date '+%F %T') $1: other users' CPU ${other}%"
n=0
while IFS= read -r s; do
  [ -z "$s" ] && continue
  if [ "$other" -gt 6400 ]; then
    CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=${THREADS:-8} nice -n 15 ionice -c 3 $PY scripts/probe_v2.py "$s"
  else
    CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=${THREADS:-8} nice -n 15 ionice -c 3 $PY scripts/probe_v2.py "$s" &
    n=$((n+1)); if [ $n -ge 8 ]; then wait -n; n=$((n-1)); fi
  fi
done < "$1"
wait
echo "$(date '+%F %T') $1 done"
