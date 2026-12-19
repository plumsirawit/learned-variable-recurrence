#!/bin/bash
# R-tok stage-1 evaluation chain under the shared GPU lock (replaces hv2_dev_rerun2.sh + rtok_s1_search.sh, 19 Dec).
# Each step is one bounded, isolated GPU workload acquired through /tmp/lvr-spongn/coordination/gpucoord.py, so the
# other agent's jobs can interleave between steps (FIFO).
set -u
cd "$(dirname "$0")/.."
R=/tmp/lvr-spongn/runs_m4; PY=/tmp/lvr-spongn/venv/bin/python
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --isolated --sentinel-dir $PWD"
pick() {
  $PY - "$1" <<'PY'
import json, sys, glob
arm = sys.argv[1]; R = "/tmp/lvr-spongn/runs_m4"
runs = {float(p.rsplit("_lr", 1)[1]): p for p in glob.glob(f"{R}/rtok_{arm}_lr*") if glob.glob(p + "/result.json")}
if arm == "C":
    runs[3e-4] = f"{R}/tg_auto_v1"
nll = {lr: json.load(open(p + "/result.json"))["final"]["dev_nll_char"] for lr, p in runs.items()}
best = min(nll.values()); lr = min(l for l, v in nll.items() if v <= best * 1.01)
print(runs[lr]); print(arm, nll, "->", lr, file=sys.stderr)
PY
}
# 1. atomic EI2 dev_hv2 rerun (pre-guard harness, as the other dev_hv2 runs)
$G --name ei2-atomic-devhv2-search --hours 1.5 -- env NOWAIT=1 GUARD=false STATES=prefix \
  bash scripts/p2_dev.sh hv2 atomic:$R/p2EI2_atomic_lr0.0003
# 2. stage-1 searches, one arm per lock acquisition
C=$(pick C 2>>$R/rtok_pick.log); S=$(pick S16 2>>$R/rtok_pick.log); B=$(pick B16 2>>$R/rtok_pick.log)
echo "$(date) picked $C $S $B" >> $R/rtok_pick.log
for P in $C $S $B; do
  $G --name rtok-search-$(basename $P) --hours 1.5 -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok auto:$P
done
# 3. pointer arm (trained under the legacy lock holder)
until [ -e $R/rtok_S16P_lr0.0001/result.json ] && [ -e $R/rtok_S16P_lr0.0003/result.json ] && [ -e $R/rtok_S16P_lr0.001/result.json ]; do sleep 120; done
P=$(pick S16P 2>>$R/rtok_pick.log); echo "$(date) picked $P" >> $R/rtok_pick.log
$G --name rtok-search-$(basename $P) --hours 1.5 -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh rtok auto:$P
date > $R/RTOK_S1_SEARCH_DONE
