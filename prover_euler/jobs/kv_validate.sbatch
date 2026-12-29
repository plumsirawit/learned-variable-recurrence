#!/bin/bash
# KV-cached decoder validation (director note 2026-12-29_kv_cache_decoder.md): (a) logits, (b) tokens for six arms;
# (c) exact hwcmp50 parity with the cached decoder (D8-42M s1 vs Zahedi; R-LN-21M s1 vs the C1 parent re-score);
# (d) one timed search, frozen vs cached decoder, W = 1. January allowance (not C1b's ledger). Aggregates on stdout.
#SBATCH -A ls_math
#SBATCH --job-name=pe-kvval
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=12
#SBATCH --mem-per-cpu=2900m
#SBATCH --tmp=40g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"
pe_py; pe_mini
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
F="$PE_ROOT/programme_c_fits"; B="$PE_ROOT/driver_bundle/unpacked"; R="$PE_ROOT/work/repo"; O="$PE_ROOT/work/kv"; mkdir -p "$O"
STEPS=${STEPS:-abcd}
if [[ $STEPS == *a* ]]; then
echo "== (a)(b)"; T0=$(date +%s)
"$PE_PY" -I "$PE_CODE/pe_kv_validate.py" "$B" "$R" "$PE_ROOT/work/d2/sets/d3_train.jsonl" 24 32 41:42 "$O/ab.json" \
  D8-42M=$F/d842m_s1_run/pass4_step72502.pt R-LN-21M=$F/rln21m_s1_run2/pass4_step72502.pt \
  D4-42M=$F/d442m_s1_run/pass4_step72502.pt G4-42M=$F/g442m_s1_run2/pass4_step72502.pt \
  D8-84M=$F/d884m_s1_run1/pass4_step72502.pt R-LN-42M=$F/rln42m_s1_run/pass4_step72502.pt
echo "AB_DONE wall_s=$(( $(date +%s) - T0 ))"
fi
cell(){ # label ckptdir decoder outdir W select extra
  local out="$4"; mkdir -p "$out"; rm -f "$out"/shard*.jsonl
  for i in $(seq 0 $(($5-1))); do
    "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$B" --repo "$R" --ckpt "$F/$2/pass4_step72502.pt" \
      --targets "$PE_ROOT/work/targets/miniF2F_Valid.jsonl" --env-repo "$PE_MINI_REPO" --toolchain-bin "$PE_MINI_TC" \
      --workdir "$TMPDIR/w_$1_$i" --out "$out/shard$i.jsonl" --seed 41 --shard "$i/$5" --label "$2" \
      --select "$6" --decoder "$3" $7 > "$out/shard$i.log" 2>&1 &
  done; wait
}
if [[ $STEPS == *c* ]]; then
for P in d842m_s1_run rln21m_s1_run2; do
  echo "== (c) $P cached"; T0=$(date +%s)
  cell c_$P $P cached "$PE_ROOT/work/results/kvpar_$P" 8 "$PE_ROOT/work/hwcmp50.txt" ""
  echo "C_WALL $P $(( $(date +%s) - T0 ))"
done
"$PE_PY" -I -c 'import json,glob,sys
root=sys.argv[1]
z={r["rel"]:(r["solved_at"],bool(r["verified"])) for r in json.load(open(sys.argv[2]))["per_item"]}
ref={}
for p in glob.glob(root+"/rescore_rln21m_s1_run2/shard*.jsonl"):
    for r in map(json.loads,open(p)): ref[r["rel"]]=(r.get("solved_at"),bool(r.get("verified")))
for P,base in (("d842m_s1_run",z),("rln21m_s1_run2",{k:ref.get(k) for k in z})):
    e={}
    for p in glob.glob(root+"/kvpar_"+P+"/shard*.jsonl"):
        for r in map(json.loads,open(p)): e[r["rel"]]=(r.get("solved_at"),bool(r.get("verified")))
    m=sum(k in e and e[k]==base[k] for k in base); sv=sum(v[1] for v in e.values()); sb=sum(bool(v and v[1]) for v in base.values())
    print(json.dumps({"parity":P,"of":len(base),"done":len(e),"match":m,"verified_cached":sv,"verified_ref":sb,"ref_missing":sum(v is None for v in base.values())}))
' "$PE_ROOT/work/results" "$PE_ROOT/hwcmp/hwcmp50_zahedi_outcomes.json" | tee "$O/c.json"
fi
if [[ $STEPS == *d* ]]; then
head -1 "$PE_ROOT/work/hwcmp50.txt" > "$TMPDIR/one.txt"
for dec in frozen cached; do
  echo "== (d) $dec"; cell d_$dec d842m_s1_run $dec "$PE_ROOT/work/results/kvtime_$dec" 1 "$TMPDIR/one.txt" --timers
  "$PE_PY" -I -c 'import json,sys; r=json.loads(open(sys.argv[1]).readline()); print(json.dumps({"decoder":r["decoder"],"wall_s":r["wall_s"],"expansions":r["expansions"],"candidates":r["candidates_tried"],"solved_at":r["solved_at"],**r["timers"]}))' "$PE_ROOT/work/results/kvtime_$dec/shard0.jsonl" | tee -a "$O/d.json"
done
fi
echo KV_DONE
