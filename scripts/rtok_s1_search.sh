#!/bin/bash
# R-tok stage 1 evaluation chain (reports/prover/rtok_protocol.md), each step with the GPU to itself:
#  1. wait for the atomic EI2 dev_hv2 rerun (hv2_dev_rerun2.sh) to finish;
#  2. pick lr per arm by final dev_nll_char (ties within 1% -> lower lr); dev800 v2 searches (prefix states, guard on)
#     for C, S16, B16 (+auto) into runs_p2/dev_rtok;
#  3. train the pointer arm S16P (same lr grid, configs/rtok_s1p.jsonl), pick its lr the same way, search it.
set -u
cd "$(dirname "$0")/.."
R=/tmp/lvr-spongn/runs_m4
until [ -e /tmp/lvr-spongn/runs_p2/dev_hv2/atomic_p2EI2_atomic_lr0.0003/DONE ]; do sleep 120; done
pick() {  # pick ARM -> run dir
  /tmp/lvr-spongn/venv/bin/python - "$1" <<'PY'
import json, sys, glob
arm = sys.argv[1]; R = "/tmp/lvr-spongn/runs_m4"
runs = {float(p.rsplit("_lr", 1)[1]): p for p in glob.glob(f"{R}/rtok_{arm}_lr*") if glob.glob(p + "/result.json")}
if arm == "C":
    runs[3e-4] = f"{R}/tg_auto_v1"
nll = {lr: json.load(open(p + "/result.json"))["final"]["dev_nll_char"] for lr, p in runs.items()}
best = min(nll.values())
lr = min(l for l, v in nll.items() if v <= best * 1.01)
print(runs[lr]); print(arm, nll, "->", lr, file=sys.stderr)
PY
}
C=$(pick C 2>>$R/rtok_pick.log); S=$(pick S16 2>>$R/rtok_pick.log); B=$(pick B16 2>>$R/rtok_pick.log)
echo "$(date) picked $C $S $B" >> $R/rtok_pick.log
STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok auto:$C auto:$S auto:$B
LVR_RUNS=$R /tmp/lvr-spongn/venv/bin/python scripts/run_queue_gpu.py configs/rtok_s1p.jsonl \
  --script scripts/train_tacgen.py --maxj 3 --vram_frac 0.3
P=$(pick S16P 2>>$R/rtok_pick.log); echo "$(date) picked $P" >> $R/rtok_pick.log
STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok auto:$P
date > $R/RTOK_S1_SEARCH_DONE
