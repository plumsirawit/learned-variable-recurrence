#!/bin/bash
# January runner prep: generic CPU step (Eigen 31 Dec note). Usage: sbatch ... jan_cpu.sbatch SCRIPT ARGS...
#SBATCH -A ls_math
#SBATCH --job-name=pe-jancpu
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=01:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
PYTHONPATH="$PE_ROOT/pylib" "$PE_PY" "$@"
