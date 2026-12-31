#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=5 CORES=12-15,26,27
for stage in '' '-stage1'; do
  for size in pilot large; do
    until test -s "../recipes/$size.done"; do
      python3 -c 'from track_d.control import start; start()'
      sleep 90
    done
    tag="recipe-$size$stage"
    if ! test -s "../recipes/$tag/whole.json"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.recipe_eval "$tag" >> "../$tag-eval.log" 2>&1
    fi
    if ! test -s "../capacity/panel/transitions-v1/$tag.json"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.transition "$tag" >> "../$tag-audit.log" 2>&1
    fi
  done
done
