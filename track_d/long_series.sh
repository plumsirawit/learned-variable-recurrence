#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=12-13 PYTHONDONTWRITEBYTECODE=1
await_exposure_file() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
}
case "$1" in
  fit)
    await_exposure_file ../obligations/obligation-pilot-41.done
    bash track_d/cpu.sh track_d.long_eval gate ;;
  eval) export THREADS=5 CORES=0-5 ;;
  *) exit 2 ;;
esac
for pair in pilot-29 large-29 large-41 pilot-41; do
  size="${pair%-*}"
  seed="${pair#*-}"
  modes='compact broad'
  if test "$seed" = 41; then modes='broad compact'; fi
  for mode in $modes; do
    job="longfit-$pair-$mode"
    if test "$1" = fit; then
      if ! test -s "../exposure/$job.done"; then
        bash track_d/cpu.sh track_d.long_eval budget "$size"
        bash track_d/queue.sh "$job" >> "../$job.log" 2>&1
        test -s "../exposure/$job.done"
      fi
    else
      await_exposure_file "../exposure/$job.done"
    fi
  done
  if test "$1" = fit && test -s ../type-context/likelihood.json && test -e ../type-release && ! test -s ../type-context/typedraw-pilot-41.done; then
    bash track_d/type_verify.sh sample
  fi
  if test "$1" = eval; then
    if ! test -s "../exposure/longfit-$pair.eval"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.long_eval main "$size" "$seed" >> "../longfit-$pair-eval.log" 2>&1
    fi
    if test "$pair" = large-29 || test "$pair" = pilot-41; then
      if ! test -s "../exposure/additional-$seed.eval"; then
        /usr/bin/time -v bash track_d/cpu.sh track_d.long_eval additional "$seed" >> "../longfit-additional-$seed.log" 2>&1
      fi
    fi
  fi
done
if test "$1" = eval; then
  THREADS=1 /usr/bin/time -v bash track_d/cpu.sh track_d.long_report >> ../longfit-report.log 2>&1
fi
