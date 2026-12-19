#!/bin/bash
#SBATCH --job-name=lvr-mathlib
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=4G
#SBATCH --time=01:30:00
#SBATCH --output=track_c/runs/%j.log
# Isolated, pinned port of scripts/setup_lean.sh for Euler.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
git rev-parse HEAD
date -Is
umask 077
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
mkdir -p "$base"
cd "$base"
export XDG_CACHE_HOME="$base/cache" MATHLIB_CACHE_DIR="$base/cache/mathlib"
export LEAN_NUM_THREADS="${SLURM_CPUS_PER_TASK:?}" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PATH="$base/lean-4.37.0-rc2-linux/bin:$PATH" GIT_TERMINAL_PROMPT=0
test "$(git -C mathlib4 rev-parse HEAD)" = 0c200c9b54fe785fbaeea52be8f47c60245788bc
if [[ $1 == build ]]; then
  echo '21f6c1950765a2fcfd34d9925904fe0032f85ca0601df147037b38b3fe0a1ce6  lean-4.37.0-rc2-linux.tar.zst' | sha256sum -c -
  tar --zstd -xf lean-4.37.0-rc2-linux.tar.zst
  cd mathlib4
  lean --version
  lake build cache
  lake env printenv LEAN_PATH > "$base/lean-path"
elif [[ $1 == unpack ]]; then
  cd mathlib4
  lake exe cache unpack
  printf 'import Mathlib\n#check Nat.add_zero\n' > "$base/Test.lean"
  lake env lean "$base/Test.lean"
else exit 2
fi
date -Is
