#!/bin/bash
# Queue only after the previous ticket has returned. Never acquire more than one at a time.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
wait_for_path() {
  while ! test -e "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 120
  done
}
wait_for_path ../supply-neural.log
test -s ../supply/B/batch-1008.json
test -s ../supply/S/batch-1008.json
bash track_d/queue.sh repeat >> ../repeat.log 2>&1
test -s ../seed29-J-10/summary.json
bash track_d/queue.sh terminal >> ../terminal-fit.log 2>&1
test -s ../terminal-V-29/summary.json
export THREADS=5 CORES=16-21
/usr/bin/time -v bash track_d/cpu.sh track_d.replicate seed29-T-10 seed29-J-10 >> ../replicate29.log 2>&1
wait_for_path ../direct/char-T-10-replay.json
export CORES=6-11
/usr/bin/time -v bash track_d/cpu.sh track_d.direct seed29-T-10 terminal-{A,M,V}-{17,29} >> ../direct-children.log 2>&1
