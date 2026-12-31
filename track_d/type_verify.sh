#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=12-15 PYTHONDONTWRITEBYTECODE=1
await_type_input() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
}
case "$1" in
  sample)
    await_type_input ../obligations/obligation-pilot-41.done
    test -s ../type-context/likelihood.json
    for pair in pilot-29 large-29 large-41 pilot-41; do
      if ! test -s "../type-context/typedraw-$pair.done"; then
        test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 550
        bash track_d/queue.sh "typedraw-$pair" >> "../typedraw-$pair.log" 2>&1
        test -s "../type-context/typedraw-$pair.done"
      fi
    done ;;
  verify)
    for seed in 29 41; do
      for size in pilot large; do
        await_type_input "../type-context/typedraw-$size-$seed.done"
      done
      for label in main additional; do
        if ! test -s "../type-context/$label/report-$seed-0.json"; then
          /usr/bin/time -v bash track_d/cpu.sh track_d.type_draw check "$label" "$seed" >> "../typecheck-$label-$seed.log" 2>&1
        fi
      done
    done ;;
  *) exit 2 ;;
esac
