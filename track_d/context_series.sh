#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=12-15 THREADS=1 PYTHONDONTWRITEBYTECODE=1
folder=../context-generation
context_wait() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 120
  done
}
context_room() {
  python3 -c 'from track_d.control import start; start()'
  test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt "$1"
}
context_ticket() {
  if ! test -s "$folder/$1.done"; then
    context_room 550
    bash track_d/queue.sh "$1" >> "../$1.log" 2>&1
    test -s "$folder/$1.done"
  fi
}
case "$1" in
  run)
    context_wait ../repeat-check/41.done
    if ! test -s "$folder/contextfit-pilot-29.done"; then context_room 2700; fi
    for family in pilot-29 large-29 large-41 pilot-41; do
      context_ticket "contextfit-$family"
    done
    for stream in 0 1; do
      if test "$stream" = 1 && ! test -s "$folder/contextdraw-pilot-29-1.done"; then
        python3 -c 'from track_d.control import start; start()'
        left=$(bash track_d/cpu.sh track_d.capacity remaining)
        [[ "$left" =~ ^[0-9]+$ ]]
        if test "$left" -le 1600; then
          echo 'Insufficient reserve for second stream' > "$folder/one-stream"
          exit 0
        fi
      fi
      for family in pilot-29 large-29 large-41 pilot-41; do
        context_ticket "contextdraw-$family-$stream"
      done
    done ;;
  verify)
    for stream in 0 1; do
      for seed in 29 41; do
        for size in pilot large; do
          until test -s "$folder/contextdraw-$size-$seed-$stream.done"; do
            python3 -c 'from track_d.control import start; start()'
            if test "$stream" = 1 && test -s "$folder/one-stream"; then exit 0; fi
            sleep 120
          done
        done
        for label in main additional; do
          if ! test -s "$folder/$label/report-$seed-$stream.json"; then
            /usr/bin/time -v bash track_d/cpu.sh track_d.context_check "$label" "$seed" "$stream" >> "../contextcheck-$label-$seed-$stream.log" 2>&1
          fi
        done
      done
    done ;;
  *) exit 2 ;;
esac
