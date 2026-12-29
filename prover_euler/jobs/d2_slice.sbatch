#!/bin/bash
# C1 diagnosis D2 slice: selection, seeded 20-file pilot, cost projection, trace (profile 1, parity-checked), sets.
# Tracing cap: 30 CPU core-h total (spec); this job keeps the slice trace within BUDGET_H consumed core-h.
#SBATCH -A ls_math
#SBATCH --job-name=pe-d2slice
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=60g
#SBATCH --time=08:00:00
source "$PE_CODE/jobs/pe_common.sh"; source "$PE_CODE/jobs/d2_common.sh"
pe_py; pe_post; d2_prep
export PATH="$PE_POST_TC:$PATH"; BUDGET_H=${BUDGET_H:-27}; PROCS=${PROCS:-10}
D="$PE_ROOT/work/d2"
d2_irepl 1 "$TMPDIR/post/pe-env/repl" "$TMPDIR/irepl1" || { echo IREPL_BUILD_FAIL; exit 3; }
"$PE_PY" -I "$PE_CODE/pe_diag/d2_select.py" "$D/decls_train.jsonl.gz" "$D/src_train.tar.gz" \
   "$D/decls_post.jsonl.gz" "$D/src_post.tar.gz" "$D/selected.json" || exit 4
chmod 600 "$D/selected.json"
"$PE_PY" -I -c 'import json,random,sys
fs=sorted({d["file"] for d in json.load(open(sys.argv[1]))["decls"]}); random.Random(20261229).shuffle(fs)
open(sys.argv[2],"w").write("\n".join(fs)+"\n"); open(sys.argv[3],"w").write("\n".join(fs[:20])+"\n")
print("SLICE_FILES", len(fs))' "$D/selected.json" "$TMPDIR/order.txt" "$TMPDIR/pilot.txt"
R(){ "$PE_PY" -I "$PE_CODE/pe_diag/d2_trace.py" "$D2_PREP" "$PE_POST_REPO" "$TMPDIR/irepl1/.lake/build/bin/repl" "$1" "$2" --sel "$D/selected.json" --procs $PROCS; }
R "$TMPDIR/pilot.txt" "$TMPDIR/trace_pilot.jsonl"
"$PE_PY" -I -c 'import json,sys
recs=[json.loads(l) for l in open(sys.argv[1])]; order=[l.strip() for l in open(sys.argv[2]) if l.strip()]
budget=float(sys.argv[3])*3600; used=sum(r["cpu_s"] for r in recs); mean=used/len(recs)
proj=mean*len(order); n=len(order) if proj<=budget else max(20,int(budget/mean))
print(json.dumps({"pilot_files":len(recs),"pilot_cpu_core_h":round(used/3600,3),"mean_cpu_s_per_file":round(mean,1),
  "files_total":len(order),"projected_core_h_all":round(proj/3600,2),"budget_core_h":budget/3600,
  "files_traced":n,"subsampled":n<len(order)}))
open(sys.argv[4],"w").write("\n".join(order[20:n])+"\n")' "$TMPDIR/trace_pilot.jsonl" "$TMPDIR/order.txt" "$BUDGET_H" "$TMPDIR/rest.txt"
R "$TMPDIR/rest.txt" "$TMPDIR/trace_rest.jsonl"
cat "$TMPDIR/trace_pilot.jsonl" "$TMPDIR/trace_rest.jsonl" > "$D/slice_trace.jsonl"; chmod 600 "$D/slice_trace.jsonl"
"$PE_PY" -I "$PE_CODE/pe_diag/d2_sets.py" "$D/pairs_index.jsonl.gz" "$PE_ROOT/work/anc12/rows.jsonl" "$D/sets" \
   --slice "$D/slice_trace.jsonl" "$D/selected.json"
