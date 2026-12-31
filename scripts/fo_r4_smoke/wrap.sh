#!/bin/bash
# smoke-only stand-in for a slot-locked launcher: 6 global slot locks, exit 70 if none is free
for s in 0 1 2 3 4 5; do
  exec 9>$SMOKE_LOCKDIR/slot$s.lock
  if flock -n 9; then exec /tmp/lvr-spongn/venv/bin/python "$@"; fi
  exec 9>&-
done
echo "no free slot lock" >&2; exit 70
