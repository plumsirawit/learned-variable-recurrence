#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=10-11 PYTHONDONTWRITEBYTECODE=1
await_deferred_input() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 45
  done
}
case "$1" in
  sample)
    await_deferred_input ../exposure/longfit-pilot-41-compact.done
    await_deferred_input ../type-context/typedraw-pilot-41.done ;;
  check) export CORES=12-13 ;;
  *) exit 2 ;;
esac
for wave in 0 1 2; do
  for arm in pilot-29-compact large-29-compact large-29-broad pilot-29-broad large-41-broad pilot-41-broad pilot-41-compact large-41-compact; do
    job="defer-$arm-$wave"
    if test "$1" = sample; then
      await_deferred_input "../deferred/$job-inputs.json"
      if ! test -s "../deferred/$job.done"; then
        test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 550
        bash track_d/queue.sh "$job" >> "../$job.log" 2>&1
        test -s "../deferred/$job.done"
      fi
    else
      await_deferred_input "../deferred/$job.done"
      if ! test -s "../deferred/$job.json"; then
        /usr/bin/time -v bash track_d/cpu.sh track_d.deferred_tree "$job" >> "../$job-check.log" 2>&1
      fi
    fi
  done
done
if test "$1" = check; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.deferred_report >> ../deferred-report.log 2>&1
fi
