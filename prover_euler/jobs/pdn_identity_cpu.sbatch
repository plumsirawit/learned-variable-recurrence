#!/bin/bash
# Noise 2x2: sigma = 0 bit-identity check on CPU (deterministic fp32; the trainer's own device="cpu" path), 5 steps.
#SBATCH -A ls_math
#SBATCH --job-name=pe-pdnidc
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=01:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
W="$PE_ROOT/work/pdn"; C="$PE_CODE/pd_noise"; export PD_DS="$W/ds" PD_RUNS="$TMPDIR/newruns"
mkdir -p "$PD_RUNS" "$TMPDIR/refruns" /tmp/lvr-spongn; chmod 700 /tmp/lvr-spongn
cp "$W/runs/vocab.json" "$PD_RUNS/"; cp "$W/runs/vocab.json" "$TMPDIR/refruns/"
ln -sfn "$W/ds" /tmp/lvr-spongn/mathlib_ds; ln -sfn "$TMPDIR/refruns" /tmp/lvr-spongn/runs_m4
trap 'rm -f /tmp/lvr-spongn/mathlib_ds /tmp/lvr-spongn/runs_m4; rmdir /tmp/lvr-spongn 2>/dev/null' EXIT
S(){ echo "{\"seed\": 1, \"track\": \"auto\", \"steps\": 5, \"bs\": 8, \"warmup\": 1000, \"eval_every\": 100000, \"goal_max\": 1200, \"device\": \"cpu\", \"threads\": 4, \"loop\": {\"pre\": 1, \"core\": 2, \"coda\": 1, \"r\": 3, \"ln\": true}, \"lr\": 0.001, \"name\": \"$1\"$2}"; }
cd "$C"
"$PE_PY" pd_tacgen.py train "$(S id_rln_ref1 '')" | tail -1
"$PE_PY" pd_tacgen.py train "$(S id_rln_ref2 '')" | tail -1
"$PE_PY" pd_noise.py train "$(S id_rln_new0 ', "noise_sigma": 0')" | tail -1
"$PE_PY" pd_noise.py train "$(S id_rln_n01 ', "noise_sigma": 0.1')" | tail -1
"$PE_PY" pd_tacgen.py train "$(S id_inj_ref ', "pd": "inj"')" | tail -1
"$PE_PY" pd_noise.py train "$(S id_inj_new0 ', "pd": "inj", "noise_sigma": 0')" | tail -1
"$PE_PY" pd_noise.py train "$(S id_inj_n01 ', "pd": "inj", "noise_sigma": 0.1')" | tail -1
R="$TMPDIR/refruns"; N="$PD_RUNS"
"$PE_PY" identity_check.py "$R/id_rln_ref1" "$R/id_rln_ref2" "$N/id_rln_new0" "$N/id_rln_n01"
"$PE_PY" identity_check.py "$R/id_inj_ref" "$N/id_inj_new0" "$N/id_inj_n01"
