#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=10-11 PYTHONDONTWRITEBYTECODE=1
await_tail_file() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 75
  done
}
case "$1" in
  fit)
    await_tail_file ../label-control/labeldraw-pilot-41.done
    for pair in pilot-29 large-29 large-41 pilot-41; do
      await_tail_file "../exposure/densecheck-$pair.json"
      job="tailfit-$pair"
      if ! test -s "../transfer-peak/$job.done"; then
        test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 1320
        bash track_d/queue.sh "$job" >> "../$job.log" 2>&1
        test -s "../transfer-peak/$job.done"
      fi
    done ;;
  eval)
    export THREADS=5 CORES=0-5
    for seed in 29 41; do
      for size in pilot large; do
        await_tail_file "../transfer-peak/tailfit-$size-$seed.done"
      done
      await_tail_file "../exposure/additional-$seed.eval"
      if ! test -s "../transfer-peak/tailrate-$seed.json"; then
        /usr/bin/time -v bash track_d/cpu.sh track_d.tail_eval "$seed" >> "../tailrate-$seed.log" 2>&1
      fi
    done ;;
  *) exit 2 ;;
esac
