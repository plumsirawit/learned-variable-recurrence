#!/bin/bash
# Parallel queue runner for v2-D (CPU only). Skips finished runs (result.json), resumes from ckpt.
# Launches only while my concurrent jobs (train_v2 + probe_v2) < MAXJ and no STOP/PAUSE sentinel;
# limits to 1 job if other users' CPU > 50% of the machine. Usage: run_queue_v2.sh queue.jsonl
cd "$(dirname "$0")/.."
PY=/tmp/lvr-spongn/venv/bin/python
MAXJ=${MAXJ:-4}; THREADS=${THREADS:-8}
while IFS= read -r s; do
  [ -z "$s" ] && continue
  name=$(echo "$s" | python3 -c 'import sys,json;print(json.load(sys.stdin)["name"])')
  [ -f /tmp/lvr-spongn/runs_v2d/$name/result.json ] && continue
  pgrep -u "$USER" -f "\"name\": \"$name\"" > /dev/null && { echo "already running: $name"; continue; }
  while true; do
    [ -f STOP ] && { echo "STOP sentinel: no new launches"; wait; exit 0; }
    mine=$(pgrep -u "$USER" -fc "scripts/train_v2d.py")
    other=$(ps -eo user:32=,pcpu= | awk -v me="$USER" '$1!=me && $1!="root" {s+=$2} END {print int(s)}')
    lim=$MAXJ; [ "$other" -gt 6400 ] && lim=1
    if [ ! -f PAUSE ] && [ "$mine" -lt "$lim" ]; then break; fi
    sleep 60
  done
  echo "$(date '+%F %T') launch $name (mine=$mine other=${other}%)"
  s2=$(echo "$s" | python3 -c "import sys,json;d=json.load(sys.stdin);d.setdefault('threads',$THREADS);print(json.dumps(d))")
  ( CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=$THREADS nice -n 15 ionice -c 3 $PY scripts/train_v2d.py "$s2" > /tmp/lvr-spongn/runs_v2d/$name.out 2>&1; rc=$?; echo "$(date '+%F %T') done $name rc=$rc" ) &
  sleep 5
done < "$1"
wait
echo "$(date '+%F %T') queue $1 finished"
