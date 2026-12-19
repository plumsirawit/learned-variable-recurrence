#!/bin/bash
# R-tok stage 2 (rtok_protocol Amendment 2): S2a portfolio search, S2b char-pointer training, CP dev search.
# Every GPU step is its own gpucoord ticket, so other agents' queued jobs interleave (FIFO).
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4
# S2a: C k4 + S16P k4 per expansion
$G --name rtok-s2a-portfolio --hours 0.5 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true \
  EXTRA="\"policy2\": \"$R/rtok_S16P_lr0.001\", \"k1\": 4" bash scripts/p2_dev.sh rtok_s2mix auto:$R/rtok_C_lr0.001
# S2b: CP training, 2 lrs concurrently in one ticket
$G --name rtok-s2b-CP-train-2runs --hours 3.5 -- bash -c '
  for i in 1 2; do S=$(sed -n ${i}p configs/rtok_s2_cp.jsonl); N=$(echo "$S" | python3 -c "import json,sys; print(json.load(sys.stdin)[\"name\"])")
    /tmp/lvr-spongn/venv/bin/python scripts/train_tacgen.py "$S" > /tmp/lvr-spongn/runs_m4/$N.out 2>&1 & done; wait'
# pick by final dev_nll_char (ties within 1% -> lower lr)
BEST=$(python3 - <<'PY'
import json
r={lr: json.load(open(f"/tmp/lvr-spongn/runs_m4/rtok_CP_lr{lr}/result.json"))["final"]["dev_nll_char"] for lr in (0.0003, 0.001)}
b=min(r.values()); lr=min(l for l,v in r.items() if v<=b*1.01); print(f"/tmp/lvr-spongn/runs_m4/rtok_CP_lr{lr}")
PY
)
echo "$(date) CP pick $BEST" >> $R/rtok_pick.log
$G --name rtok-s2b-CP-search --hours 0.5 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok_s2 auto:$BEST
date > $R/RTOK_S2_DONE
