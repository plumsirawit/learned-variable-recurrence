#!/bin/bash
#SBATCH --job-name=lvr-c08
#SBATCH --time=11:45:00
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=7G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
umask 077
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
out="$base/c08-${2:-$SLURM_JOB_ID}"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
tree="${C08_LOCAL:-$base}"
export PATH="$tree/lean-4.37.0-rc2-linux/bin:$PATH"
libs=$(cat "$base/lean-path")
export LEAN_PATH="$out:${libs//"$base"/"$tree"}"
test "$(git -C "$base/mathlib4" rev-parse HEAD)" = 0c200c9b54fe785fbaeea52be8f47c60245788bc
date -Is
lean --version
git rev-parse HEAD
mkdir -p "$out"
sha256sum track_c/{TrackCProbe.lean,prefix.py,prefix.sh} > "track_c/runs/$SLURM_JOB_ID.sha"
if [[ -e $out/code.sha ]]; then
  cmp "$out/code.sha" "track_c/runs/$SLURM_JOB_ID.sha"
else
  cp "track_c/runs/$SLURM_JOB_ID.sha" "$out/code.sha"
fi
cp track_c/{TrackCProbe,Regression}.lean "$out/"
(cd "$out" && lean -j1 -o TrackCProbe.olean TrackCProbe.lean && lean -j1 -DElab.async=false Regression.lean > regression.log)
python3 track_c/test_prefix.py "$out/regression.log"
python3 track_c/prefix.py "$tree/mathlib4" "$out" "$1"
date -Is
