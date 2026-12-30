#!/bin/bash
# Noise 2x2 archive: 12 checkpoints (runs/pdn_*: weights, vocab, log, result), depth / greedy JSONs, analysis, logs,
# into the project area as one tar with inner SHA256SUMS and outer .sha256; read-back verification. Scratch kept.
#SBATCH -A ls_math
#SBATCH --job-name=pe-pdnarch
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=10g
#SBATCH --time=00:30:00
set -euo pipefail; umask 077
N=noise_injection_2x2_20261230; S="$TMPDIR/$N"; W="$PE_ROOT/work/pdn"; mkdir -p "$S/runs" "$S/logs"
cp -r "$W"/runs/pdn_* "$S/runs/"; cp "$W/runs/vocab.json" "$S/runs/"
cp "$W"/depth_*.json "$W"/greedy_*.json "$W/analysis.json" "$W"/*.log "$S/" ; cp "$PE_ROOT"/logs/pdn_*.log "$S/logs/"
(cd "$S" && find . -type f ! -name SHA256SUMS | sort | xargs -d '\n' sha256sum > SHA256SUMS)
OUT="$PE_DURABLE/$N.tar"; tar -C "$TMPDIR" -cf "$OUT.part" "$N" && mv "$OUT.part" "$OUT"
(cd "$PE_DURABLE" && sha256sum "$N.tar" > "$N.tar.sha256" && sha256sum -c "$N.tar.sha256")
mkdir -p "$TMPDIR/rb" && tar -C "$TMPDIR/rb" -xf "$OUT" && (cd "$TMPDIR/rb/$N" && sha256sum -c --quiet SHA256SUMS && echo "INNER_OK $(wc -l < SHA256SUMS) files")
stat -c %s "$OUT"; cut -d' ' -f1 "$PE_DURABLE/$N.tar.sha256"
