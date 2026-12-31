#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=3
pids=()
for key in 29-pilot-2-5 29-large-6-9 41-large-16-19 41-pilot-26-29; do
  pair=${key%-*-*}
  CORES=${key#*-*-} /usr/bin/time -v bash track_d/cpu.sh track_d.prefix_rank "${pair%-*}" "${pair#*-}" >> "../rank-$pair.log" 2>&1 &
  pids+=($!)
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
