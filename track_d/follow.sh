#!/bin/bash
# Local, bounded completion checks for the four already frozen evaluations.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=3 CORES=12-15
for task in 'track_d.score norm_num' 'track_d.score decide' 'track_d.dev formal-192-17' 'track_d.dev formal-64-17' 'track_d.score Distill' 'track_d.score RL'; do
  read -r module label <<< "$task"
  case "$label" in
    formal*) result="../dev-$label/summary.json";;
    *) result="../mixed-checks/$label.json";;
  esac
  if test -e "$result"; then continue; fi
  until python3 - "$label" <<'PY'
import sys,json
from track_d.control import ROOT,blocked
name=sys.argv[1]
if blocked():
    sys.exit(2)
if name.startswith('formal'):
    path=ROOT/name/'summary.json'
    if not path.exists():
        sys.exit(1)
    data=json.loads(path.read_text())
    sys.exit(int(data['step']!=data['steps']))
if name in ('Distill','RL'):
    sys.exit(int(not (ROOT/'mixed'/f'{name}-12.json').exists()))
PY
  do
    if [ "$?" != 1 ]; then exit 2; fi
    sleep 60
  done
  /usr/bin/time -v bash track_d/cpu.sh "$module" "$label" >> "../eval-$label.log" 2>&1
done
