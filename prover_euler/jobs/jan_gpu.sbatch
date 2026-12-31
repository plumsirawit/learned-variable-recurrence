#!/bin/bash
# January runner prep: whole-node 2x RTX 4090 job(s). Usage: sbatch [--nodes=2] ... jan_gpu.sbatch SCRIPT ARGS...
#SBATCH -A ls_math
#SBATCH --job-name=pe-jangpu
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gpus-per-node=rtx_4090:2
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=40g
#SBATCH --time=01:00:00
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -2
srun --kill-on-bad-exit=1 "$PE_CODE/jobs/jan_node.sh" "$@"
