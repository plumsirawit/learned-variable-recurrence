#!/bin/bash
# No new GPU tickets until the final D0 queue child has returned.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=22-25 PYTHONDONTWRITEBYTECODE=1
wait_novel() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 120
  done
}
wait_novel ../cutoff-report.json
wait_novel ../supply-report.json
for arm in S17 S29 B; do
  if bash track_d/cpu.sh track_d.novel_generate screen "$arm"; then :; else
    if [ "$?" != 3 ]; then exit 2; fi
    # Report absence of the screen separately from tool errors.
    echo "No rollout for $arm"
    continue
  fi
  if ! test -s "../novel/$arm/batch-8176.json"; then
    bash track_d/queue.sh "novel-$arm" >> "../novel-$arm.log" 2>&1
  fi
  test -s "../novel/$arm/batch-8176.json"
done
wait_novel ../novel/F/verified.json
for arm in S17 S29 B; do
  if test -s "../novel/$arm/batch-8176.json" && ! test -s "../novel/$arm/verified.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.novel "$arm" >> "../novel-$arm-check.log" 2>&1
  fi
done
