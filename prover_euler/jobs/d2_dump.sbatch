#!/bin/bash
# C1 diagnosis D2: declaration dump in one environment (ENVK=train|post). CPU only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-d2dump
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=12g
#SBATCH --tmp=40g
#SBATCH --time=01:30:00
source "$PE_CODE/jobs/pe_common.sh"
: "${ENVK:?}"
D="$PE_ROOT/work/d2"; mkdir -p "$D"
if [ "$ENVK" = train ]; then pe_train; R=$PE_TRAIN_REPO; T=$PE_TRAIN_TC; else pe_post; R=$PE_POST_REPO; T=$PE_POST_TC; fi
cp "$PE_CODE/pe_diag/dump_decls.lean" "$TMPDIR/dump_decls.lean"
export PE_DUMP_OUT="$TMPDIR/decls_$ENVK.jsonl"
cd "$R" && PATH="$T:$PATH" /usr/bin/time -v lake env lean "$TMPDIR/dump_decls.lean" 2>&1 | grep -v "^\s*\(Page\|Socket\|Signals\|Swaps\|File system\|Average\|Exit\|Minor\|Major\|Voluntary\|Involuntary\|Percent\)" | tail -12
wc -l "$PE_DUMP_OUT"
gzip -c "$PE_DUMP_OUT" > "$D/decls_$ENVK.jsonl.gz"; chmod 600 "$D/decls_$ENVK.jsonl.gz"
# source snapshot of Mathlib/ for statement-text checks (one archive)
tar -C "$R" -czf "$D/src_$ENVK.tar.gz" Mathlib; chmod 600 "$D/src_$ENVK.tar.gz"
ls -la "$D"
