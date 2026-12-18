#!/bin/bash
# Launched after local staging by local_prefix.sh.
set -euo pipefail
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
tree="${C08_LOCAL:?}"
group=c12
extra=()
if [[ -n ${3:-} ]]; then
  group=c14
  extra=("$base/c12-$3")
fi
out="$base/$group-${2:-$SLURM_JOB_ID}"
old="$base/c08-$1"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PATH="$tree/lean-4.37.0-rc2-linux/bin:$PATH"
libs=$(cat "$base/lean-path")
export LEAN_PATH="${libs//"$base"/"$tree"}:$out"
mkdir -p "$out"
date -Is
git rev-parse HEAD
lean --version
sha256sum track_c/{TrackCProbe.lean,Chain.lean.in,ChainRegression.lean,chain.py,chain.sh,prefix.py} > "track_c/runs/$SLURM_JOB_ID.sha"
if [[ -e $out/code.sha ]]; then
  cmp "$out/code.sha" "track_c/runs/$SLURM_JOB_ID.sha"
else
  cp "track_c/runs/$SLURM_JOB_ID.sha" "$out/code.sha"
fi
( sed '/^def test /,$d' track_c/TrackCProbe.lean; cat track_c/Chain.lean.in ) > "$out/TrackCProbe.lean"
cp track_c/ChainRegression.lean "$out/"
(cd "$out" && lean -j1 -o TrackCProbe.olean TrackCProbe.lean && lean -j1 -DElab.async=false ChainRegression.lean > reg.log)
python3 track_c/chain.py "$tree/mathlib4" "$out" "$old" "${extra[@]}"
date -Is
