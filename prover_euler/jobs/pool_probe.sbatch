#!/bin/bash
#SBATCH -A ls_math
#SBATCH --job-name=pe-pool-probe
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=30g
#SBATCH --time=00:30:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
python3 -I "$PE_CODE/pe_pool_probe.py" "$PE_TRAIN_REPO" "$PE_CODE/../reports/science_v2/programme_c/c1_target_pool.jsonl"
