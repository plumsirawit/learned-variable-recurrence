#!/bin/bash
# S3 re-expansion searches (reports/prover/s3_reexpand_protocol.md). Queues each ticket only when my 24 h GPU share is
# <= 0.45, or the lock is free with nothing pending (GPU would idle). Aborts on a missing DONE.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4; NOTE=/tmp/lvr-spongn/coordination/notes.md
ok_to_queue() {
  /usr/bin/python3 /tmp/lvr-spongn/coordination/gpucoord.py status 2>&1 | /usr/bin/python3 -c '
import sys, re, ast
t = sys.stdin.read()
sh = ast.literal_eval(re.search(r"share: (\{[^}]*\})", t).group(1)).get("claude", 1)
idle = "lock: FREE" in t and "pending: []" in t
sys.exit(0 if sh <= 0.45 or idle else 1)'
}
for T in s3_rx1 s3_rx2; do
  until ok_to_queue; do sleep 300; done
  $G --name s3-reexpand-$T --hours 1.0 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true EXTRA='"reexpand": 2.0' bash scripts/p2_dev.sh $T auto:$R/rtok_C_lr0.001
  [ -e /tmp/lvr-spongn/runs_p2/dev_$T/auto_rtok_C_lr0.001/DONE ] || { date > $R/S3_FAILED
    echo "- $(date '+%F %H:%M %Z') claude: my S3 chain aborted at $T (no further tickets from it)." >> $NOTE; exit 1; }
done
date > $R/S3_DONE
