#!/bin/bash
# Science v2 C0 lr selection on swart (20 Dec, full priority): 8 runs, 3-slot pool, longest first.
# Replaces the wave loop of sv2_c0_chain.sh (throughput done by hand after the R OOM fix).
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; R=/tmp/lvr-spongn/runs_m4
ORDER="3 4 5 6 7 8 1 2"   # D8, R, G4, D4
$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD --name sv2-c0-lrsel --hours 10 -- \
  bash -c "for i in $ORDER; do while [ \$(jobs -rp | wc -l) -ge 3 ]; do sleep 20; done; S=\$(sed -n \${i}p configs/sv2_c0_lrsel.jsonl); $PY scripts/train_tacgen.py \"\$S\" > $R/lrsel_\$i.log 2>&1 & sleep 5; done; wait"
for n in $(python3 -c 'import json;[print(json.loads(l)["name"]) for l in open("configs/sv2_c0_lrsel.jsonl")]'); do
  [ -e $R/$n/result.json ] || { date > $R/SV2_LRSEL_FAILED; echo "lr selection: $n missing" | mail -s "[LVR] C0 lr selection FAILED" work@sirawit.space; exit 1; }; done
date > $R/SV2_LRSEL_DONE
