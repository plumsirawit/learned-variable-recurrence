#!/bin/bash
# Probe 1 Part B archive (director, 30 Dec): per-item cell results, analysis, NLL-by-r, ledger inputs and logs into
# the project area as one tar with an inner SHA256SUMS and an outer .sha256; read-back verification. Scratch kept.
#SBATCH -A ls_math
#SBATCH --job-name=pe-p1arch
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=10g
#SBATCH --time=00:30:00
set -euo pipefail; umask 077
N=probe1_partB_rsweep_20261230; S="$TMPDIR/$N"; mkdir -p "$S/results" "$S/logs"
for d in "$PE_ROOT"/work/results/p1_*; do cp -r "$d" "$S/results/"; done
cp "$PE_ROOT/work/p1_analysis.json" "$PE_ROOT/work/p1_cell_elapsed.json" "$PE_ROOT/work/probe1_ledger_start.txt" "$PE_ROOT/work/p1_submitted.txt" "$S/"
cp "$PE_ROOT"/logs/p1*.log "$S/logs/"
(cd "$S" && find . -type f ! -name SHA256SUMS | sort | xargs -d '\n' sha256sum > SHA256SUMS)
OUT="$PE_DURABLE/$N.tar"; tar -C "$TMPDIR" -cf "$OUT.part" "$N" && mv "$OUT.part" "$OUT"
(cd "$PE_DURABLE" && sha256sum "$N.tar" > "$N.tar.sha256" && sha256sum -c "$N.tar.sha256")
mkdir -p "$TMPDIR/rb" && tar -C "$TMPDIR/rb" -xf "$OUT" && (cd "$TMPDIR/rb/$N" && sha256sum -c --quiet SHA256SUMS && echo "INNER_OK $(wc -l < SHA256SUMS) files")
stat -c %s "$OUT"; cut -d' ' -f1 "$PE_DURABLE/$N.tar.sha256"
