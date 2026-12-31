#!/bin/bash
# Training-depth ablation archive: 27 runs (runs/tda_*: A1 checkpoints every 5k + final weights, vocab, logs, result,
# ckpt_log), depth / greedy JSONs, analysis, spec-parity re-measurement, train logs, job logs; one tar in the project
# area with inner SHA256SUMS and an outer .sha256; read-back verification; then the Drive copy (rclone check). Scratch kept.
#SBATCH -A ls_math
#SBATCH --job-name=pe-tdaarch
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=20g
#SBATCH --time=02:00:00
set -euo pipefail; umask 077
N=train_depth_ablation_20261231; S="$TMPDIR/$N"; W="$PE_ROOT/work/pdn"; mkdir -p "$S/runs" "$S/logs"
cp -r "$W"/runs/tda_* "$S/runs/"
cp "$W"/tda_depth_*.json "$W"/tda_greedy_*.json "$W"/tda_analysis.json "$W"/tda_parity_pdn_inj_n0_s1.json "$W"/tda_*.log "$S/"
cp "$W"/tda_ledger_start.txt "$S/"; cp "$PE_ROOT"/logs/tda_*.log "$S/logs/"
(cd "$S" && find . -type f ! -name SHA256SUMS | sort | xargs -d '\n' sha256sum > SHA256SUMS)
OUT="$PE_DURABLE/$N.tar"; tar -C "$TMPDIR" -cf "$OUT.part" "$N" && mv "$OUT.part" "$OUT"
(cd "$PE_DURABLE" && sha256sum "$N.tar" > "$N.tar.sha256" && sha256sum -c "$N.tar.sha256")
mkdir -p "$TMPDIR/rb" && tar -C "$TMPDIR/rb" -xf "$OUT" && (cd "$TMPDIR/rb/$N" && sha256sum -c --quiet SHA256SUMS && echo "INNER_OK $(wc -l < SHA256SUMS) files")
echo "SIZE $(stat -c %s "$OUT") SHA256 $(cut -d' ' -f1 "$PE_DURABLE/$N.tar.sha256")"
module load eth_proxy 2>/dev/null || true
rclone copy --user-agent generic-client "$OUT" gdrive:lvr-prover-artifacts/ && rclone copy --user-agent generic-client "$OUT.sha256" gdrive:lvr-prover-artifacts/
rclone check --user-agent generic-client --one-way --include "$N.tar*" "$PE_DURABLE" gdrive:lvr-prover-artifacts/ && echo DRIVE_CHECK_OK
