#!/bin/bash
# Waits for runs_p2/READY_FOR_TEST (dev r2 done), runs the locked P2 test (v1, C at dev-chosen lr, EI-r2; both
# tracks; one policy at a time, GPU alone), then resumes the track-B BFS-Prover miniF2F run (resumable).
set -u
cd "$(dirname "$0")/.."
M=/tmp/lvr-spongn/runs_m4
while [ ! -e /tmp/lvr-spongn/runs_p2/READY_FOR_TEST ]; do sleep 60; done
bash scripts/p2_test.sh final \
  atomic:$M/tg_atomic_v1 auto:$M/tg_auto_v1 \
  atomic:$M/p2C_atomic_lr0.0001 auto:$M/p2C_auto_lr0.0003 \
  atomic:$M/p2EI2_atomic_lr0.0003 auto:$M/p2EI2_auto_lr5e-05
SPEC='{"name": "bfs_v2_7b_e32", "hf_policy": "/tmp/lvr-spongn/models/BFS-Prover-V2-7B", "track": "full", "gpu_mem": 0.5, "split": "Test", "shard": 0, "nshards": 1, "k": 8, "temp": 1.0, "max_exp": 32, "max_s": 900, "tac_timeout": 10}'
/tmp/lvr-spongn/venv_vllm/bin/python scripts/minif2f_search.py "$SPEC" >> /tmp/lvr-spongn/bfs_e32.out 2>&1
