#!/bin/bash
# Recipe Addendum 4 item 4, step 2: statement elaboration census on Lean v4.37.0-rc2 / Mathlib 0c200c9b (env-train),
# with miniF2F also on its own 4.24 env (env-minif2f) as the drift control. PutnamBench at the bundle pin 5fb50bbc
# (source text only; its own 4.33.1 env is not built, so there is no control for it). CPU only. Aggregates to stdout.
#SBATCH -A ls_math
#SBATCH --job-name=pe-census
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=7g
#SBATCH --tmp=60g
#SBATCH --time=06:00:00
source "$PE_CODE/jobs/pe_common.sh"
module load eth_proxy
O="$PE_ROOT/work/elab437"; mkdir -p "$O"
pe_train; pe_mini
git init -q "$TMPDIR/putnam" && git -C "$TMPDIR/putnam" remote add origin https://github.com/trishullab/PutnamBench.git
git -C "$TMPDIR/putnam" fetch -q --depth 1 origin 5fb50bbcdc24954889e571005dee91c199384360 && git -C "$TMPDIR/putnam" checkout -q FETCH_HEAD
echo "PUTNAM_HEAD $(git -C "$TMPDIR/putnam" rev-parse HEAD) files=$(ls "$TMPDIR/putnam/lean4/src"/*.lean | wc -l)"
echo "MINIF2F_HEAD_LINES $(head -q -n 3 "$PE_MINI_REPO"/MiniF2F/Valid/*.lean | cut -c1-30 | sort | uniq -c | sort -rn | head -5 | tr "\n" ";")"
echo "MINIF2F_TREE $(ls "$PE_MINI_REPO"/MiniF2F | tr "\n" " ")"
echo "PUTNAM_IMPORTS $(cat "$TMPDIR/putnam/lean4/src"/*.lean | grep '^import' | sort | uniq -c | tr '\n' ';')"
C="$PE_CODE/pe_elab_census.py"; J=14
for s in Valid Test; do
  python3 -I "$C" "miniF2F_$s@4.37" "$PE_MINI_REPO/MiniF2F/$s" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" "$O/miniF2F_${s}_437.jsonl" --rewrite-imports --jobs $J
  python3 -I "$C" "miniF2F_$s@4.24" "$PE_MINI_REPO/MiniF2F/$s" "$PE_MINI_REPO" "$PE_MINI_TC" "$O/miniF2F_${s}_424.jsonl" --jobs $J
done
python3 -I "$C" "PutnamBench@4.37" "$TMPDIR/putnam/lean4/src" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" "$O/PutnamBench_437.jsonl" --jobs $J
chmod 600 "$O"/*; echo CENSUS_DONE
