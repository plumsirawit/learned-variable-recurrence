#!/bin/bash
# 4.37 driver port check (recipe Addenda 4-5) on Lean v4.37.0-rc2 / Mathlib 0c200c9b, synthetic fixtures. CPU only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-drv437
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=40g
#SBATCH --time=01:00:00
source "$PE_CODE/jobs/pe_common.sh"
pe_train
python3 -I "$PE_CODE/pe_driver437_test.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" \
  "$PE_ROOT/evaldev437/${PORT_BODY:-driver_body_437.lean}" "$TMPDIR/drv437"
for f in "$TMPDIR"/drv437/err_*.log; do [ -s "$f" ] && { echo "STDERR $(basename "$f")"; grep -m5 -E "error" "$f" | cut -c1-300; }; done
echo DRV437_DONE
