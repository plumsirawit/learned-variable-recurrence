#!/bin/bash
# Spec section 6 parity: re-measure the 2x2 INJ s1 checkpoint with the extended r list (tda.py depth, bf16 = the run's
# class, RTX 4090 = the 2x2's hardware). Its r = 3 value must match the 2x2 report exactly.
#SBATCH -A ls_math
#SBATCH --job-name=pe-tdapar
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=01:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
W="$PE_ROOT/work/pdn"; export PD_DS="$W/ds" PD_RUNS="$W/runs" TDA_AMP=bf16
echo "DEVICE $(nvidia-smi --query-gpu=name --format=csv,noheader)"
cd "$PE_CODE/pd_fp16"
"$PE_PY" tda.py depth "$W/runs/pdn_inj_n0_s1" "$W/tda_parity_pdn_inj_n0_s1.json" 1,2,3,4,6,8,12,16,24,32,48,64 > "$W/tda_parity.log" 2>&1; tail -n 2 "$W/tda_parity.log"
"$PE_PY" -I -c 'import json,sys
a=json.load(open(sys.argv[1]))["nll_by_r"]; b=json.load(open(sys.argv[2]))["nll_by_r"]
for r in sorted(a, key=int): print("r", r, "2x2", a[r], "tda", b.get(r), "exact", a[r] == b.get(r))' "$W/depth_pdn_inj_n0_s1.json" "$W/tda_parity_pdn_inj_n0_s1.json"
