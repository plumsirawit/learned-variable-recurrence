#!/bin/bash
# Durable single-archive copy of C1 private outputs (checkpoints, pairs, targets, per-search results) to project storage.
#SBATCH -A ls_math
#SBATCH --job-name=pe-archive
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=2g
#SBATCH --time=02:00:00
set -euo pipefail; umask 077
: "${PE_ROOT:?}" "${PE_DURABLE:?}"
N=c1_results_20261229.tar
cd "$PE_ROOT/work"
tar -cf "$PE_DURABLE/$N.tmp" c1 results/c1_r1_* results/c1_r2_* results/primary_* results/optional_* results/rescore_* results/hwcmp50_*
mv "$PE_DURABLE/$N.tmp" "$PE_DURABLE/$N"
(cd "$PE_DURABLE" && sha256sum "$N" > "$N.sha256" && sha256sum -c "$N.sha256")
tar -tf "$PE_DURABLE/$N" | wc -l
ls -la "$PE_DURABLE/$N"
