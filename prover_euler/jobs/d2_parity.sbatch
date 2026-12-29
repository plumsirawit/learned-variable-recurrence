#!/bin/bash
# C1 diagnosis D2, rendering parity at the pin (director-approved; before any D2 score). CPU only, training env.
#SBATCH -A ls_math
#SBATCH --job-name=pe-d2parity
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=40g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; source "$PE_CODE/jobs/d2_common.sh"
pe_py; pe_train; d2_prep
export PATH="$PE_TRAIN_TC:$PATH"
D="$PE_ROOT/work/d2"; mkdir -p "$D"; A="$PE_ROOT/work/anc12"; B="$PE_ROOT/driver_bundle/unpacked/code/anc12"
IDX="$D/pairs_index.jsonl.gz"
[ -f "$IDX" ] || "$PE_PY" -I "$PE_CODE/pe_diag/d2_index.py" "$B" "$A/pairs" "$A/rows.jsonl" "$IDX" &
for P in 0 1; do d2_irepl $P "$TMPDIR/train/pe-env/repl" "$TMPDIR/irepl$P" || { echo "IREPL_BUILD_FAIL $P"; exit 3; }; echo "IREPL_OK profile=$P"; done
wait
# two seeded train-partition pin files with 50-300 pairs
"$PE_PY" -I -c 'import gzip,json,random,collections,sys
c=collections.Counter(); s={}
for l in gzip.open(sys.argv[1],"rt"):
    r=json.loads(l); c[r["f"]]+=1; s[r["f"]]=r["s"]
cand=sorted(f for f,n in c.items() if 50<=n<=300 and s[f]=="train")
pick=random.Random(20261229).sample(cand,2); print("PARITY_FILES",pick,[c[f] for f in pick],file=sys.stderr)
open(sys.argv[2],"w").write("\n".join(pick)+"\n")' "$IDX" "$TMPDIR/parity_files.txt"
for P in 0 1; do
  "$PE_PY" -I "$PE_CODE/pe_diag/d2_trace.py" "$D2_PREP" "$PE_TRAIN_REPO" "$TMPDIR/irepl$P/.lake/build/bin/repl" \
    "$TMPDIR/parity_files.txt" "$D/parity_trace_p$P.jsonl" --procs 2
done
"$PE_PY" -I "$PE_CODE/pe_diag/d2_parity.py" "$IDX" "$A/rows.jsonl" "$D"/parity_trace_p0.jsonl "$D"/parity_trace_p1.jsonl
