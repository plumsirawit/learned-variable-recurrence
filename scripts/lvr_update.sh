#!/bin/bash
# One progress update = STATUS line + commit + push + email (owner, 21 Dec: the coordinator agent reads only git).
# Usage: scripts/lvr_update.sh "SUBJECT" "STATUS TEXT (one paragraph)"
set -e
cd "$(dirname "$0")/.."
NOW=$(date '+%Y-%m-%d %H:%M CET')
python3 - "$NOW" "$2" <<'PY'
import sys
p = 'reports/STATUS.md'; s = open(p).read().split('\n')
s.insert(2, f"- {sys.argv[1]}: {sys.argv[2]}")
open(p, 'w').write('\n'.join(s))
PY
git add reports/STATUS.md
git commit -qm "Status: $1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push -q origin main
# NO_EMAIL=1: git-only update (director 51133e0: notify Plum only at the first matched block, each complete wave or a blocker)
if [ -z "$NO_EMAIL" ]; then
  printf '%s\n\n%s\n' "$NOW" "$2" | mail -s "[LVR-Claude-swart] $1" work@sirawit.space
fi
git log --oneline -1
