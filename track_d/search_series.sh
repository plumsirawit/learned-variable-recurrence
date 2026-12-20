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
case "$1" in
  symbol)
    for seed in 29 41; do
      for wave in 0 1 2; do check_step symbol "$seed" "$wave"; done
    done ;;
  *) exit 2 ;;
esac
