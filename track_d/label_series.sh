#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=10-11 PYTHONDONTWRITEBYTECODE=1
await_label_input() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 75
  done
}
case "$1" in
  fit)
    await_label_input ../deferred/defer-large-41-compact-2.done
    for pair in pilot-29 large-29 large-41 pilot-41; do
      for op in labelfit labeldraw; do
        job="$op-$pair"
        if ! test -s "../label-control/$job.done"; then
          test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 550
          bash track_d/queue.sh "$job" >> "../$job.log" 2>&1
          test -s "../label-control/$job.done"
        fi
      done
    done ;;
  check)
    for seed in 29 41; do
      for size in pilot large; do
        await_label_input "../label-control/labeldraw-$size-$seed.done"
      done
      for label in main additional; do
        if ! test -s "../label-control/$label/combined-$seed.json"; then
          /usr/bin/time -v bash track_d/cpu.sh track_d.label_check "$label" "$seed" >> "../labelcheck-$label-$seed.log" 2>&1
        fi
      done
    done ;;
  *) exit 2 ;;
esac
