#!/bin/bash
# Science v2 C0: throughput measurement (400 steps per arm D4/D8/R/G4, isolated) to replace cost estimates.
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
until ok_to_queue; do sleep 300; done
$G --name sv2-c0-throughput --hours 0.3 --isolated -- bash -c 'for i in 1 2 3 4; do S=$(sed -n ${i}p configs/sv2_c0_tput.jsonl); '"$PY"' scripts/train_tacgen.py "$S" || exit 1; done'
for a in D4 D8 R G4; do [ -e $R/sv2c0_tput_$a/result.json ] || { date > $R/SV2_TPUT_FAILED; exit 1; }; done
date > $R/SV2_TPUT_DONE
