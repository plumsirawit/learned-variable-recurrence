#!/bin/bash
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1-diag2
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=40g
#SBATCH --time=00:40:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
P="$PE_ROOT/work/c1/probe"; cd "$PE_TRAIN_REPO"; export PATH="$PE_TRAIN_TC:$PATH"
for j in 0 1 10; do
  for v in plain withlean; do
    f="$TMPDIR/d_${j}_$v.lean"
    if [ $v = plain ]; then cp "$P/fail_$j.lean" "$f"; else { echo "import Lean"; cat "$P/fail_$j.lean"; } > "$f"; fi
    echo "=== $j $v"; set +eo pipefail; rc=0; timeout 120 lake env lean "$f" > "$f.out" 2>&1 || rc=$?; grep -c "error" "$f.out"; grep -A3 "error" "$f.out" | head -8 | cut -c1-300; echo "rc=$rc"
  done
done
