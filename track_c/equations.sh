#!/bin/bash
#SBATCH --job-name=lvr-c06
#SBATCH --time=03:55:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=6G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
out=track_c/runs/$SLURM_JOB_ID
mkdir -p "$out"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1
lean="$HOME/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean"
git rev-parse HEAD
sha256sum track_c/{Collect.lean,Equations.lean.in,Imports.lean,slate.py}
"$lean" --version
[[ $1 == full || $1 == smoke ]]
test ! -f STOP && test ! -f PAUSE || exit 2
export SLATES="$out/slates.tsv" RESULTS="$out/results.jsonl"
"$lean" -j1 track_c/Imports.lean >"$out/imports.log"
time python3 track_c/slate.py "$2" "$out/imports.log" "$1" >"$SLATES"
wc -l "$SLATES"
sed '/^def features /,$d' track_c/Collect.lean >"$out/Run.lean"
cat track_c/Equations.lean.in >>"$out/Run.lean"
time "$lean" -j1 "$out/Run.lean"
test "$(wc -l < "$SLATES")" -eq "$(wc -l < "$RESULTS")"
if [[ $1 == full ]]; then
  python3 track_c/equations.py "$out" >"$out/summary.partial"
  mv "$out/summary.partial" "$out/summary.json"
fi
