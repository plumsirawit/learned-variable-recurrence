#!/bin/bash
#SBATCH -A ls_math
#SBATCH --job-name=pe-c2-tests
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=20g
#SBATCH --time=00:30:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
cd "$PE_CODE" && "$PE_PY" -m unittest -v pe_c2.tests.test_c2 2>&1 | tail -25
