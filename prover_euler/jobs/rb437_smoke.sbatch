#!/bin/bash
# CPU smoke of the 4.37 re-baseline path (pe_search + port + shim + log_fail), D8-42M s1 parent, 3 Valid + 3 dev
# targets, B = 2, policy on CPU. Aggregates only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-rbsmk
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=50g
#SBATCH --time=02:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py; pe_train
S="$TMPDIR/sm"; mkdir -p "$S"
head -3 "$PE_ROOT/work/targets/miniF2F_Valid.jsonl" > "$S/v.jsonl"
"$PE_PY" -I -c 'import json,sys; u=set(open(sys.argv[2]).read().split()); n=0
for l in open(sys.argv[1]):
    if json.loads(l)["rel"] in u and n<3: sys.stdout.write(l); n+=1' "$PE_ROOT/work/targets/devpanel710_plain_437.jsonl" "$PE_ROOT/work/targets/devpanel710_usable_437.txt" > "$S/d.jsonl"
for p in v d; do
  "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
    --ckpt "$PE_ROOT/programme_c_fits/d842m_s1_run/pass4_step72502.pt" --targets "$S/$p.jsonl" \
    --env-repo "$PE_TRAIN_REPO" --toolchain-bin "$PE_TRAIN_TC" --workdir "$S/w$p" --out "$S/$p.out.jsonl" --seed 41 \
    --label smoke --decoder cached --device cpu --max-exp 2 --driver-body "$PE_ROOT/evaldev437/driver_body_437.lean" --log-fail 2>&1 | tail -n 3
  "$PE_PY" -I -c 'import json,sys,collections
rs=[json.loads(l) for l in open(sys.argv[1])]; C=collections.Counter()
for r in rs:
    C["searches"]+=1; C["errors"]+=r.get("errors",0); C["solved"]+=r.get("solved_at") is not None; C["verified"]+=bool(r.get("verified"))
    for c in r.get("fail_log",{}).get("calls",[]):
        C["call_"+str(c["status"])]+=1
        if c["status"]=="E": C["E_with_text"]+=bool(c.get("err")); C["E_abort_only"]+="abortTactic" in (c.get("err") or "")
print("SMOKE", sys.argv[2], json.dumps(dict(C)))' "$S/$p.out.jsonl" $p
done
echo SMOKE_DONE
