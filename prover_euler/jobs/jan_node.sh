#!/bin/bash
# Per-node launcher for the January runner (srun runs one copy per node). Extracts the python env on the node, then
# torchrun with 2 local ranks; c10d rendezvous on the first node of the allocation. Args: SCRIPT ARGS...
source "$PE_CODE/jobs/pe_common.sh"; pe_py
export PYTHONPATH="$PE_ROOT/pylib" OMP_NUM_THREADS=2 TORCH_NCCL_ASYNC_ERROR_HANDLING=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
MASTER=$(scontrol show hostnames "$SLURM_JOB_NODELIST" | head -1)
NPN=${NPROC_PER_NODE:-2}
exec "$PE_PY" -m torch.distributed.run --nnodes="$SLURM_NNODES" --nproc_per_node="$NPN" --node_rank="$SLURM_NODEID" \
  --rdzv_backend=c10d --rdzv_endpoint="$MASTER:29517" --rdzv_id="$SLURM_JOB_ID" "$@"
