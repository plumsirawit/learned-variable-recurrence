#!/bin/bash
# C1 diagnosis D3 parse share (CPU): the driver's tactic-parser check at the pin, on every D3 sample text.
#SBATCH -A ls_math
#SBATCH --job-name=pe-d3parse
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=40g
#SBATCH --time=02:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py; pe_train
D="$PE_ROOT/work/d2"; SD="${SD:-$D/${OUTTAG:-scores_a}}"
"$PE_PY" -I "$PE_CODE/pe_diag/d3_parse_io.py" prep "$SD" "$TMPDIR/parse_in.txt" "$TMPDIR/parse_index.json"
cp "$PE_CODE/pe_diag/parse_check.lean" "$TMPDIR/"
export PE_PARSE_IN="$TMPDIR/parse_in.txt" PE_PARSE_OUT="$TMPDIR/parse_out.txt"
(cd "$PE_TRAIN_REPO" && PATH="$PE_TRAIN_TC:$PATH" lake env lean "$TMPDIR/parse_check.lean" 2>&1 | tail -3)
"$PE_PY" -I "$PE_CODE/pe_diag/d3_parse_io.py" collect "$TMPDIR/parse_index.json" "$TMPDIR/parse_out.txt" "$SD/parse.json"
chmod 600 "$SD/parse.json"
