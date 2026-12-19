#!/bin/bash
# Science v2 B1-E14: frozen M4 dev search of Track D's 8 v2-pool E14 checkpoints (read-only), gated on GPU share.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4
ok_to_queue() {
  /usr/bin/python3 /tmp/lvr-spongn/coordination/gpucoord.py status 2>&1 | /usr/bin/python3 -c '
import sys, re, ast
t = sys.stdin.read()
sh = ast.literal_eval(re.search(r"share: (\{[^}]*\})", t).group(1)).get("claude", 1)
idle = "lock: FREE" in t and "pending: []" in t
sys.exit(0 if sh <= 0.45 or idle else 1)'
}
for n in wide-T-10 capacity-large-17-10 capacity-reference-29-10 capacity-large-29-10 wide-T-3 capacity-large-17-3 capacity-reference-29-3 capacity-large-29-3; do
  until ok_to_queue; do sleep 300; done
  $G --name sv2-b1-e14-$n --hours 0.4 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh sv2_e14 auto:$R/td_$n
  [ -e /tmp/lvr-spongn/runs_p2/dev_sv2_e14/auto_td_$n/DONE ] || { date > $R/SV2_E14_FAILED; exit 1; }
done
date > $R/SV2_E14_DONE
