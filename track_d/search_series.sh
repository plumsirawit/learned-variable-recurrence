#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=8-11 PYTHONDONTWRITEBYTECODE=1
check_step() {
  local label="$1-$2-$3"
  if ! test -s "../integrated/$label.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.search_tree "$@" >> "../search-$label.log" 2>&1
  fi
  test -s "../integrated/$label.json"
}
await_search_file() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 60
  done
}
case "$1" in
  symbol)
    for seed in 29 41; do
      for wave in 0 1 2; do check_step symbol "$seed" "$wave"; done
    done ;;
  policy)
    await_search_file ../integrated/symbol-41-2.json
    for wave in 0 1 2; do
      for pair in pilot-29 large-29 large-41 pilot-41; do
        if test "$wave" = 0; then
          await_search_file "../context-generation/contextdraw-$pair-0.done"
        else
          await_search_file "../integrated/tree-$pair-$wave.done"
        fi
        check_step "${pair%-*}" "${pair#*-}" "$wave"
      done
    done ;;
  sample)
    await_search_file ../context-generation/contextdraw-pilot-41-1.done
    for wave in 1 2; do
      for pair in pilot-29 large-29 large-41 pilot-41; do
        await_search_file "../integrated/$pair-$((wave-1)).json"
        job="tree-$pair-$wave"
        if ! test -s "../integrated/$job.done"; then
          test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 550
          bash track_d/queue.sh "$job" >> "../$job.log" 2>&1
        fi
        test -s "../integrated/$job.done"
      done
    done ;;
  *) exit 2 ;;
esac
