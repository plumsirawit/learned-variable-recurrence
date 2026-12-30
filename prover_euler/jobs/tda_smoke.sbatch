#!/bin/bash
# Training-depth ablation: smoke (A1 hook, A2 log, r-bar 32 memory, dense path, extended sweep) + spec section 6
# parity re-measure of the 2x2 INJ s1 checkpoint with the extended r list. One RTX 4090.
#SBATCH -A ls_math
#SBATCH --job-name=pe-tdasmk
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=02:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
W="$PE_ROOT/work/pdn"; export PD_DS="$W/ds" PD_RUNS="$TMPDIR/runs" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2
mkdir -p "$PD_RUNS"; cp "$W/runs/vocab.json" "$PD_RUNS/"; cd "$PE_CODE/pd_noise"
RL=1,2,3,4,6,8,12,16,24,32,48,64
"$PE_PY" tda.py depth "$W/runs/pdn_inj_n0_s1" "$W/tda_parity_inj_s1.json" $RL | tail -1
python3 -c "import json;a=json.load(open('$W/tda_parity_inj_s1.json'))['nll_by_r'];b=json.load(open('$W/depth_pdn_inj_n0_s1.json'))['nll_by_r'];print('PARITY r3', a['3'], b['3'], a['3']==b['3'], 'all_shared_r_equal', all(a[k]==b[k] for k in b))"
S(){ echo "{\"seed\": 1, \"track\": \"auto\", \"steps\": $2, \"bs\": 64, \"warmup\": 1000, \"eval_every\": 20, \"goal_max\": 1200, \"device\": \"cuda\", \"threads\": 2, \"vram_frac\": 0.9, $3 \"lr\": 0.001, \"name\": \"$1\", \"compile\": true, \"a2_ref\": \"$W/runs/pdn_inj_n0_s1/log.jsonl\"}"; }
T0=$(date +%s); "$PE_PY" tda.py train "$(S smk_r32 40 '"loop": {"pre": 1, "core": 2, "coda": 1, "r": 32, "ln": true}, "pd": "inj",')" 2>&1 | grep -E "CKPT|step|Error|error" | tail -5; echo "r32 40 steps wall $(( $(date +%s)-T0 ))s"
nvidia-smi --query-gpu=memory.used --format=csv,noheader
T0=$(date +%s); "$PE_PY" tda.py train "$(S smk_d8 40 '"L": 8,')" 2>&1 | grep -E "CKPT|Error" | tail -3; echo "d8 wall $(( $(date +%s)-T0 ))s"
ls "$PD_RUNS/smk_r32" "$PD_RUNS/smk_d8"
"$PE_PY" tda.py depth "$PD_RUNS/smk_r32" "$TMPDIR/d32.json" 1,3,64 | tail -2; python3 -c "import json;d=json.load(open('$TMPDIR/d32.json'));print(d['nll_by_r'], d['diag_maxr']['R'], len(d['diag_maxr']['rel_step']))"
"$PE_PY" tda.py depth "$PD_RUNS/smk_d8" "$TMPDIR/dd.json" 1 | tail -1; cat "$TMPDIR/dd.json" | head -5
"$PE_PY" tda.py greedy "$PD_RUNS/smk_r32" "$TMPDIR/g.json" 32 64 | tail -1
