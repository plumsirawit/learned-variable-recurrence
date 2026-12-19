#!/bin/bash
# Serialize with the existing generation chain. Use a new ticket for each size.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=11
until test -e ../novel-S17-check.log; do
  python3 -c 'from track_d.control import start; start()'
  sleep 90
done
for size in pilot large; do
  left=$(bash track_d/cpu.sh track_d.capacity remaining)
  echo "$size, remaining $left seconds"
  if test "$left" -lt 180; then exit 2; fi
  bash track_d/queue.sh "recipe-$size" >> "../recipe-$size.log" 2>&1
  python3 - "$size" <<'PY'
import json,sys
from track_d.control import ROOT,start,atomic
start()
for arm in 'TBC':
    meta=json.loads((ROOT/f'recipe-{sys.argv[1]}-{arm}/summary.json').read_text())
    if meta['step']!=4800 or meta['contended']:
        raise SystemExit('invalid fit')
atomic(ROOT/f'recipes/{sys.argv[1]}.done','ok')
PY
done
