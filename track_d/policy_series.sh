#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=30
wait_for_policy_input() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 150
  done
}
wait_for_policy_input ../local-supply/audit-16384.json
if ! test -s ../local-policy/data.json; then
  THREADS=2 CORES=10-11 /usr/bin/time -v bash track_d/cpu.sh track_d.policy_data 16384 >> ../local-policy-prepare.log 2>&1
fi
wait_for_policy_input ../depth-8.json
for phase in policy rescore; do
  for suffix in pilot-29 large-29 large-41 pilot-41; do
    tag=$phase-$suffix
    if ! test -s "../local-policy/$tag.done"; then
      test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 1100
      bash track_d/queue.sh "$tag" >> "../$tag.log" 2>&1
    fi
    test -s "../local-policy/$tag.done"
  done
done
