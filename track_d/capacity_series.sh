#!/bin/bash
# Run between the two E9 turns. This process never initializes CUDA.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
capacity_turn() {
  local stage="$1" left
  left=$(THREADS=1 CORES=15 bash track_d/cpu.sh track_d.capacity remaining)
  if [ "$left" -lt 300 ]; then
    echo "GPU budget reached before $stage"
    exit 0
  fi
  bash track_d/queue.sh "capacity-$stage" >> "../capacity-$stage.log" 2>&1
}
capacity_turn large
capacity_turn compute
THREADS=5 CORES=16-21 /usr/bin/time -v bash track_d/cpu.sh track_d.medium_select >> ../medium-select.log 2>&1
capacity_turn paired
if python3 -c 'import json,sys; sys.exit(int(not json.load(open("../capacity/calibration.json"))["extend"]))'; then
  capacity_turn more-large
  capacity_turn more-reference
fi
echo 'capacity stages finished'
