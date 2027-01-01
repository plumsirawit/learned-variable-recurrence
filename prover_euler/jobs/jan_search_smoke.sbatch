#!/bin/bash
# CPU smoke of pe_search --decoder jan (JanPolicy) on the Lean v4.37.0-rc2 / Mathlib 0c200c9b harness with driver v2
# (body sha256 e7ca8fc1..., checked here). One miniF2F Valid target, B = 2, policy on CPU. Aggregates only.
#   sbatch --export=ALL,PE_CODE,JAN_CKPT=<run_dir>/weights_avg3.pt jan_search_smoke.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-jansmk
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=50g
#SBATCH --time=01:00:00
: "${JAN_CKPT:?}"
source "$PE_CODE/jobs/pe_common.sh"; pe_py; pe_train
export PYTHONPATH="$PE_ROOT/pylib"
DB="$PE_ROOT/evaldev437/driver_body_437_v2.lean"
echo "e7ca8fc10b8d32956d9a5400ac4a01c1502d7e2eb9e0973fb23d36962ed3705d  $DB" | sha256sum -c - || exit 2
S="$TMPDIR/sm"; mkdir -p "$S"
head -1 "$PE_ROOT/work/targets/miniF2F_Valid.jsonl" > "$S/v.jsonl"
"$PE_PY" "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
  --ckpt "$JAN_CKPT" --targets "$S/v.jsonl" --env-repo "$PE_TRAIN_REPO" --toolchain-bin "$PE_TRAIN_TC" \
  --workdir "$S/w" --out "$S/v.out.jsonl" --seed 41 --label jansmoke --decoder jan --device cpu --max-exp 2 \
  --driver-body "$DB" --log-fail 2>&1 | tail -n 4
"$PE_PY" -I -c 'import json,sys,collections
rs=[json.loads(l) for l in open(sys.argv[1])]; C=collections.Counter()
for r in rs:
    C["searches"]+=1; C["errors"]+=r.get("errors",0); C["solved"]+=r.get("solved_at") is not None; C["verified"]+=bool(r.get("verified"))
    C["decoder_"+str(r.get("decoder"))]+=1
    for c in r.get("fail_log",{}).get("calls",[]):
        C["call_"+str(c["status"])]+=1
print("SMOKE", json.dumps(dict(C)))' "$S/v.out.jsonl"
echo SMOKE_DONE
