#!/bin/bash
# Full dev panel (710 keys, read in place) on 4.37: build module and plain targets, check goal equivalence, and keep
# the plain targets privately (mode 600) for the re-baseline. CPU only. Aggregates to stdout.
#SBATCH -A ls_math
#SBATCH --job-name=pe-dpfull
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=60g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
T="$TMPDIR/dpf"; mkdir -p "$T"; O="$PE_ROOT/work/targets"; mkdir -p "$O"
for m in module plain; do python3 -I "$PE_CODE/pe_devpanel_targets.py" "$DP_KEYS" "$PE_TRAIN_REPO" "$T/$m.jsonl" $m; done
python3 -I "$PE_CODE/pe_devpanel_full.py" "$T/module.jsonl" "$T/plain.jsonl" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" "$T/w" 14 "$PE_ROOT/work/targets/devpanel710_usable_437.txt"
install -m 600 "$T/plain.jsonl" "$O/devpanel710_plain_437.jsonl"; install -m 600 "$T/module.jsonl" "$O/devpanel710_module_437.jsonl"; sha256sum "$O/devpanel710_plain_437.jsonl" | cut -c1-16
echo DPFULL_DONE
