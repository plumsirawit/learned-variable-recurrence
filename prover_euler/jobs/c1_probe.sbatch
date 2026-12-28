#!/bin/bash
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1-probe
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=40g
#SBATCH --time=04:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
mkdir -p "$PE_ROOT/work/c1"
python3 -I "$PE_CODE/pe_c1_targets.py" "$PE_TRAIN_REPO" "$PE_CODE/../reports/science_v2/programme_c/c1_target_pool.jsonl" "$PE_ROOT/work/c1/c1_targets_proposal.jsonl"
chmod 600 "$PE_ROOT/work/c1/c1_targets_proposal.jsonl"
python3 -I "$PE_CODE/pe_c1_probe.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" "$PE_ROOT/work/c1/c1_targets_proposal.jsonl" "$PE_ROOT/work/c1/probe" ${N:-12} ${STATUS_OUT:-}
