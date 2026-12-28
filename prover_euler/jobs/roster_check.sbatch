#!/bin/bash
#SBATCH -A ls_math
#SBATCH --job-name=pe-roster
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=30g
#SBATCH --time=00:45:00
set -euo pipefail; : "${PE_ROOT:?}"; umask 077
source "$(dirname "$0")/env_extract.sh" 2>/dev/null || source "$PE_JOBS/env_extract.sh"
M=$(pe_extract "$PE_ROOT/toolchains/env-minif2f-20261228.tar.zst" minif2f)
mkdir -p "$PE_ROOT/work/targets"
python3 -I "$PE_CODE/pe_roster_check.py" "$PE_ROOT/driver_bundle/unpacked" "$M/pe-env/miniF2F-lean4" "$PE_ROOT/work/targets"
