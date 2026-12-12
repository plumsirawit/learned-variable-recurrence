#!/bin/bash
# Launch the v2 learnability probe: 8 single-task U runs x 8 threads (64 threads total, nice 15).
# Owner-approved weekend CPU cap (2026-12-12). Falls back to sequential if other users' load > 50%.
cd "$(dirname "$0")/.."
PY=/tmp/lvr-spongn/venv/bin/python
SPECS=(
 '{"name":"t1_n8","task":1,"kw":{"n":8},"iid":[1,4],"ood":[5,8]}'
 '{"name":"t1_n16","task":1,"kw":{"n":16},"iid":[1,4],"ood":[5,8]}'
 '{"name":"t4_n8","task":4,"kw":{"n":8},"iid":[1,4],"ood":[5,7]}'
 '{"name":"t4_n16","task":4,"kw":{"n":16},"iid":[1,4],"ood":[5,8]}'
 '{"name":"t2_p4","task":2,"kw":{"n":4},"iid":[1,4],"ood":[5,8]}'
 '{"name":"t2_p8","task":2,"kw":{"n":8},"iid":[1,4],"ood":[5,8]}'
 '{"name":"t3_p17","task":3,"kw":{"p":17},"iid":[1,2],"ood":[3,3]}'
 '{"name":"t3_p5","task":3,"kw":{"p":5},"iid":[1,2],"ood":[3,3]}'
)
other=$(ps -eo user:32=,pcpu= | awk -v me="$USER" '$1!=me && $1!="root" {s+=$2} END {print int(s)}')
echo "$(date '+%F %T') other users' CPU: ${other}% ; launching ${#SPECS[@]} probes"
for s in "${SPECS[@]}"; do
  if [ "$other" -gt 6400 ]; then
    OMP_NUM_THREADS=8 nice -n 15 ionice -c 3 $PY scripts/probe_v2.py "$s"
  else
    OMP_NUM_THREADS=8 nice -n 15 ionice -c 3 $PY scripts/probe_v2.py "$s" &
  fi
done
wait
echo "$(date '+%F %T') probes done"
