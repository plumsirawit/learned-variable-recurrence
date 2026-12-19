#!/bin/bash
#SBATCH --job-name=lvr-c21-plan
#SBATCH --time=00:12:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=2G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
test ! -f STOP && test ! -f PAUSE || exit 2
test "$(git -C "$base/mathlib4" rev-parse HEAD)" = 0c200c9b54fe785fbaeea52be8f47c60245788bc
git -C "$base/mathlib4" archive HEAD Mathlib | tar -C "$TMPDIR" -xf -
python3 track_c/inventory.py "$TMPDIR" "$base/c19-$1"
