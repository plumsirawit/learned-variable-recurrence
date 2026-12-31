#!/bin/bash
# 4.37 evaluation archive (chapter close, 31 Dec): re-baseline v1 + v2 per-cell results, port/v2/strict driver bodies,
# census outputs, targets (plain + module dev panel, usable list, miniF2F), aggregates, diagnosis dump, job logs.
# Project area only (holds dev-panel-derived targets; owner-only); inner SHA256SUMS, outer .sha256, read-back. Scratch kept.
#SBATCH -A ls_math
#SBATCH --job-name=pe-e437arch
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=20g
#SBATCH --time=01:00:00
set -euo pipefail; umask 077
N=eval437_20261231; S="$TMPDIR/$N"; W="$PE_ROOT/work"; mkdir -p "$S/results" "$S/logs"
cp -r "$W"/results/rb437_* "$W"/results/rb437v2_* "$S/results/"
cp -r "$PE_ROOT/evaldev437" "$W/targets" "$W/elab437" "$S/"
cp "$W"/rb437_aggregates.json "$W"/rb437v2_aggregates.json "$W"/vfail437_dump.jsonl "$W"/hwcmp50.txt "$S/"
for p in rb437 rb437v2 vfail437 drv437 lostchk elab devpanel; do cp "$PE_ROOT"/logs/${p}*.log "$S/logs/" 2>/dev/null || true; done
(cd "$S" && find . -type f ! -name SHA256SUMS | sort | xargs -d '\n' sha256sum > SHA256SUMS)
OUT="$PE_DURABLE/$N.tar"; tar -C "$TMPDIR" -cf "$OUT.part" "$N" && mv "$OUT.part" "$OUT"
(cd "$PE_DURABLE" && sha256sum "$N.tar" > "$N.tar.sha256" && sha256sum -c "$N.tar.sha256")
mkdir -p "$TMPDIR/rb" && tar -C "$TMPDIR/rb" -xf "$OUT" && (cd "$TMPDIR/rb/$N" && sha256sum -c --quiet SHA256SUMS && echo "INNER_OK $(wc -l < SHA256SUMS) files")
echo "SIZE $(stat -c %s "$OUT") SHA256 $(cut -d' ' -f1 "$PE_DURABLE/$N.tar.sha256")"
