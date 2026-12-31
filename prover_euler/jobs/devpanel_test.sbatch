#!/bin/bash
# Dev panel targets on 4.37: build module and plain targets for a 24-key sample, then run pe_devpanel_test.py. CPU only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-dptest
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=7g
#SBATCH --tmp=40g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
T="$TMPDIR/dpt"; mkdir -p "$T"
for m in module plain; do python3 -I "$PE_CODE/pe_devpanel_targets.py" "$DP_KEYS" "$PE_TRAIN_REPO" "$T/$m.jsonl" $m --sample 24; done
python3 -I "$PE_CODE/pe_devpanel_test.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" \
  "$PE_ROOT/evaldev437/driver_body_437.lean" "$T/module.jsonl" "$T/plain.jsonl" "$T/w"
set +e +o pipefail
for m in module plain; do echo "ERRSUM $m"; for f in "$T"/w/err_${m}*.log; do [ -s "$f" ] && grep -h -m3 "error" "$f" | sed -E 's/^[^ ]*:[0-9]+:[0-9]+: //' | cut -c1-140; done | sort | uniq -c | sort -rn | head -10; done
echo DPTEST_DONE
