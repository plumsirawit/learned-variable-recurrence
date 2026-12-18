#!/bin/bash
# P2 after the round-2 pool search (reports/prover/p2_protocol.md): waits for round2/DONE, extracts cumulative
# verified pairs (rounds 1+2, shortest per theorem), fine-tunes EI-r2 per track at the dev-chosen lr
# (configs/p2_ei_r2.jsonl), pauses the track-B BFS-Prover run (tmux window lvr-jobs:bfs; it resumes from its
# results file), then runs the isolated dev search for the two EI-r2 policies. Writes runs_p2/READY_FOR_TEST.
set -u
cd "$(dirname "$0")/.."
PY=/tmp/lvr-spongn/venv/bin/python; P2=/tmp/lvr-spongn/runs_p2
while [ ! -e $P2/round2/DONE ]; do sleep 60; done
for TR in atomic auto; do
  $PY scripts/ei_extract.py "{\"dirs\": [\"$P2/round1/$TR\", \"$P2/round2/$TR\"], \"out\": \"$P2/round2/${TR}_pairs_cum.jsonl.gz\", \"track\": \"$TR\", \"retriever\": \"ret_v0\", \"k\": 16}" > $P2/round2/${TR}_extract.log 2>&1
done
LVR_RUNS=/tmp/lvr-spongn/runs_m4 $PY scripts/run_queue_gpu.py configs/p2_ei_r2.jsonl --script scripts/train_tacgen.py --maxj 2 --vram_frac 0.2
tmux kill-window -t lvr-jobs:bfs 2>/dev/null
while pgrep -u "$(id -un)" -f "[m]inif2f_search.py" > /dev/null; do sleep 10; done
date > $P2/BFS_PAUSED
bash scripts/p2_dev.sh r2 atomic:/tmp/lvr-spongn/runs_m4/p2EI2_atomic_lr0.0003 auto:/tmp/lvr-spongn/runs_m4/p2EI2_auto_lr5e-05
date > $P2/READY_FOR_TEST
