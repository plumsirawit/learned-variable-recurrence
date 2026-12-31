#!/bin/bash
# Single writer on the evaluation panel. Wakes on completed training metadata only.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=5 CORES=12-15,26-27 PYTHONDONTWRITEBYTECODE=1
wait_capacity_file() {
  while ! test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
}
wait_capacity_file ../capacity/calibration.json
wait_capacity_file ../capacity/panel/controls/summary.json
for phase in primary paired more; do
  if test -s "../capacity/panel/$phase/summary.json"; then continue; fi
  if [ "$phase" = more ] && ! python3 -c 'import json,sys; sys.exit(0 if json.load(open("../capacity/calibration.json"))["extend"] else 1)'; then break; fi
  until python3 - "$phase" <<'PY'
from track_d.control import ROOT,start
import json,sys
start()
phase=sys.argv[1]
data=json.load(open("../capacity/calibration.json"))
req=[]
if phase=='paired':
    req=[(f'capacity-{arm}-29-{lr}',3556 if arm=='compute' else 12000) for arm,lr in data['rates'].items()]
elif phase=='more':
    req=[(f'capacity-more-{arm}-17-{data["rates"][arm]}',24000) for arm in ('reference','large')]
for name,n in req:
    path=ROOT/name/'summary.json'
    if not path.exists() or json.loads(path.read_text())['step']<n:
        raise SystemExit(3)
PY
  do
    if [ "$?" != 3 ]; then exit 2; fi
    sleep 90
  done
  /usr/bin/time -v bash track_d/cpu.sh track_d.capacity_metrics "$phase" >> "../capacity-$phase-eval.log" 2>&1
done
