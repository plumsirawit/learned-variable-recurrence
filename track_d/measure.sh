#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=16-21 THREADS=5
/usr/bin/time -v bash track_d/cpu.sh track_d.scale_panel >> ../scale-panel.log 2>&1
until python3 - <<'PY'
import json
from track_d.control import ROOT,blocked
if blocked():
    raise SystemExit(2)
for arm in ('small','pilot','long'):
    for lr in (3,10):
        path=ROOT/f'scale-{arm}-{lr}'/'summary.json'
        if not path.exists():
            raise SystemExit(1)
        d=json.loads(path.read_text())
        if d['step']!=d['steps']:
            raise SystemExit(1)
PY
do
  if [ "$?" != 1 ]; then exit 2; fi
  sleep 180
done
/usr/bin/time -v bash track_d/cpu.sh track_d.scale_eval >> ../scale-eval.log 2>&1
/usr/bin/time -v bash track_d/cpu.sh track_d.scale_generate >> ../scale-greedy.log 2>&1
