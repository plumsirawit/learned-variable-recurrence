#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=16-20
wait_for_draw_input() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 150
  done
}
wait_for_draw_input ../joint-extended.json
wait_for_draw_input ../kernel-summary.json
for arm in 29-0 41-0 41-1 29-1; do
  tag=curricula-$arm
  receipt=../restarts/$tag.done
  case "$1" in
    sample)
      if ! test -s "$receipt"; then
        test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 1750
        bash track_d/queue.sh "$tag" >> "../$tag.log" 2>&1
      fi
      test -s "$receipt" ;;
    verify)
      wait_for_draw_input "$receipt"
      if ! test -s "../$tag.json"; then
        tags=$(bash track_d/cpu.sh track_d.curriculum_draws list "${arm%-*}" "${arm#*-}")
        for model in $tags; do
          if ! test -s "../restarts/$model.json"; then
            /usr/bin/time -v bash track_d/cpu.sh track_d.restarts "$model" >> "../$tag-eval.log" 2>&1
          fi
        done
        /usr/bin/time -v bash track_d/cpu.sh track_d.curriculum_search "${arm%-*}" "${arm#*-}" > "../$tag.tmp" 2>> "../$tag-eval.log"
        mv "../$tag.tmp" "../$tag.json"
      fi ;;
    *) exit 2 ;;
  esac
done
