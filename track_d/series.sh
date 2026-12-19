#!/bin/bash
# Start only after valid-RL has returned the common lock. Each stage takes a new FIFO turn.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=4 CORES=22-25 PYTHONDONTWRITEBYTECODE=1
for stage in wide-T wide-J; do
  python3 -c 'from track_d.control import start; start()'
  bash track_d/queue.sh "$stage" >> "../$stage.log" 2>&1
  python3 - "$stage" <<'PY'
from track_d.control import ROOT,start
import json,sys
start()
for suffix in ('3','10'):
    meta=json.loads((ROOT/f'{sys.argv[1]}-{suffix}/summary.json').read_text())
    if meta['contended'] or meta['step']!=12000:
        raise SystemExit('incomplete training')
PY
done
/usr/bin/time -v bash track_d/cpu.sh track_d.wide_calibrate >> ../wide-calibrate.log 2>&1
bash track_d/queue.sh decode >> ../decode.log 2>&1
for arm in char-T char-J wide-T wide-J; do
  test -s "../diversity/$arm/batch-448.json"
done
bash track_d/queue.sh supply >> ../supply.log 2>&1
test -s ../supply/B/batch-1008.json
test -s ../supply/S/batch-1008.json
THREADS=1 /usr/bin/time -v bash track_d/cpu.sh track_d.supply S B >> ../supply-neural.log 2>&1
