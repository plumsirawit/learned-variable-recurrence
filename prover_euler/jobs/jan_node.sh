#!/bin/bash
# Per-node launcher for the January runner (srun runs one copy per node). Extracts the python env on the node, then
# torchrun with 2 local ranks; c10d rendezvous on the first node of the allocation. Args: SCRIPT ARGS...
source "$PE_CODE/jobs/pe_common.sh"; pe_py
export PYTHONPATH="$PE_ROOT/pylib" OMP_NUM_THREADS=2 TORCH_NCCL_ASYNC_ERROR_HANDLING=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
MASTER=$(scontrol show hostnames "$SLURM_JOB_NODELIST" | head -1)
NPN=${NPROC_PER_NODE:-2}
# Rendezvous port per job: a fixed port let two jobs sharing a node join one c10d store, and the second job's agent died
# when the first job ended and took the store down (1 Jan, D8 AdamW grid run).
PORT=$((20000 + SLURM_JOB_ID % 20000))
exec "$PE_PY" -m torch.distributed.run --nnodes="$SLURM_NNODES" --nproc_per_node="$NPN" --node_rank="$SLURM_NODEID" \
  --rdzv_backend=c10d --rdzv_endpoint="$MASTER:$PORT" --rdzv_id="$SLURM_JOB_ID" "$@"
