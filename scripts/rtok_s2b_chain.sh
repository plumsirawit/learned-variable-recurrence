#!/bin/bash
# R-tok stage 2, second chain (19 Dec 09:4x): C re-run for the dev search noise floor; CP training (bf16 dtype fix);
# CP dev search. Aborts (FAILED marker + coordination note) when a step yields no results. Each GPU step is its own ticket.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4; NOTE=/tmp/lvr-spongn/coordination/notes.md
fail() { echo "$(date) FAILED: $1" > $R/RTOK_S2B_FAILED; echo "- $(date '+%Y-%m-%d %H:%M %Z') claude: my chain aborted: $1 (no further tickets from it)." >> $NOTE; exit 1; }
# 1) noise floor: identical C lr1e-3 search again (sampling is unseeded)
$G --name rtok-noise-C-rerun --hours 0.5 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok_noise auto:$R/rtok_C_lr0.001
[ -e /tmp/lvr-spongn/runs_p2/dev_rtok_noise/auto_rtok_C_lr0.001/DONE ] || fail "C noise rerun search"
# 2) CP training
for lr in 0.0003 0.001; do [ -e $R/rtok_CP_lr$lr ] && mv $R/rtok_CP_lr$lr $R/rtok_CP_lr${lr}_crashed_bf16_$(date +%s); done
$G --name rtok-s2b-CP-train-2runs --hours 3.5 -- bash -c '
  for i in 1 2; do S=$(sed -n ${i}p configs/rtok_s2_cp.jsonl); N=$(echo "$S" | python3 -c "import json,sys; print(json.load(sys.stdin)[\"name\"])")
    /tmp/lvr-spongn/venv/bin/python scripts/train_tacgen.py "$S" > /tmp/lvr-spongn/runs_m4/$N.out 2>&1 & done; wait'
for lr in 0.0003 0.001; do [ -e $R/rtok_CP_lr$lr/result.json ] || fail "CP lr$lr training produced no result.json"; done
BEST=$(python3 - <<'PY'
import json
r={lr: json.load(open(f"/tmp/lvr-spongn/runs_m4/rtok_CP_lr{lr}/result.json"))["final"]["dev_nll_char"] for lr in (0.0003, 0.001)}
b=min(r.values()); lr=min(l for l,v in r.items() if v<=b*1.01); print(f"/tmp/lvr-spongn/runs_m4/rtok_CP_lr{lr}")
PY
)
[ -d "$BEST" ] || fail "CP pick empty"
echo "$(date) CP pick $BEST" >> $R/rtok_pick.log
# 3) CP search
$G --name rtok-s2b-CP-search --hours 0.5 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok_s2 auto:$BEST
[ -e /tmp/lvr-spongn/runs_p2/dev_rtok_s2/auto_$(basename $BEST)/DONE ] || fail "CP search"
date > $R/RTOK_S2B_DONE
