#!/bin/bash
# Run once, after E8a controls have been launched. Does not start a GPU ticket.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=1-5 THREADS=1 PYTHONDONTWRITEBYTECODE=1
wait_for_artifact() {
  while ! test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 120
  done
}
wait_for_artifact ../cleanup/human/summary.json
for arm in T J; do
  selected=$(python3 -c 'import json,sys; print(next(x for x in json.load(open("../scale-panel/char-calibration.json"))["selected"] if x.startswith("char-"+sys.argv[1]+"-")))' "$arm")
  wait_for_artifact "../scale-panel/$selected-greedy.json"
  /usr/bin/time -v bash track_d/cpu.sh track_d.cleanup "$arm" >> "../cleanup-$arm.log" 2>&1
done
/usr/bin/time -v bash track_d/cpu.sh track_d.slate >> ../slate-cheap.log 2>&1
for arm in char-T char-J wide-T wide-J; do
  wait_for_artifact "../diversity/$arm/batch-448.json"
  /usr/bin/time -v bash track_d/cpu.sh track_d.slate "$arm" >> "../slate-$arm.log" 2>&1
done
