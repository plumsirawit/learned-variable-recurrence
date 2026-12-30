#!/bin/bash
# Park archive (director, 30 Dec): C1b results, diagnostics and fine-tuned checkpoints from scratch into the project
# area as one tar with an inner SHA256SUMS; outer .sha256; read-back verification. Scratch copies are kept.
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1barch
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=20g
#SBATCH --time=01:00:00
set -euo pipefail; umask 077
N=c1b_results_20261230; S="$TMPDIR/$N"; mkdir -p "$S/results"
cp -rL "$PE_ROOT/work/c1b" "$S/c1b"
for d in "$PE_ROOT"/work/results/c1b_*; do cp -r "$d" "$S/results/"; done
(cd "$S" && find . -type f ! -name SHA256SUMS | sort | xargs -d '\n' sha256sum > SHA256SUMS)
OUT="$PE_DURABLE/$N.tar"
tar -C "$TMPDIR" -cf "$OUT.part" "$N" && mv "$OUT.part" "$OUT"
(cd "$PE_DURABLE" && sha256sum "$N.tar" > "$N.tar.sha256")
# read back: outer checksum, then extract and check every member against the inner SHA256SUMS
(cd "$PE_DURABLE" && sha256sum -c "$N.tar.sha256")
mkdir -p "$TMPDIR/rb" && tar -C "$TMPDIR/rb" -xf "$OUT" && (cd "$TMPDIR/rb/$N" && sha256sum -c --quiet SHA256SUMS && echo "INNER_OK $(wc -l < SHA256SUMS) files")
ls -la "$OUT"; du -h "$OUT"; cat "$PE_DURABLE/$N.tar.sha256" | cut -d' ' -f1
