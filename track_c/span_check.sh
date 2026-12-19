#!/bin/bash
#SBATCH --job-name=lvr-c-span
#SBATCH --time=00:05:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
export PATH="${C08_LOCAL:-$base}/lean-4.37.0-rc2-linux/bin:$PATH"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1
export LEAN_PATH="${TMPDIR:?}"
cp track_c/{ProofSpan,SpanFixture}.lean "$TMPDIR/"
cd "$TMPDIR"
lean -j1 -o ProofSpan.olean ProofSpan.lean
lean -j1 -DElab.async=false SpanFixture.lean | tee fixture.log
python3 "$SLURM_SUBMIT_DIR/track_c/span.py" fixture
