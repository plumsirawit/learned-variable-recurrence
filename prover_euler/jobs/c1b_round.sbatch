#!/bin/bash
# C1b end of a round's search: completeness check (every eligible target x 4 seeds searched exactly once per parent,
# across 2080 Ti pieces and 4090 shards), then self pairs per parent (pe_c1b_pairs.py, A = 4), then the stop rule
# (round 1: fewer than 100 pairs over all 4 parents -> exit 3, no fine-tune runs). CPU only.
#   sbatch --export=ALL,PE_ROOT,PE_CODE,ROUND=1|2 c1b_round.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1bround
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=12g
#SBATCH --time=01:00:00
set -euo pipefail; umask 077
: "${ROUND:?}"
C="$PE_ROOT/work/c1b"; RES="$PE_ROOT/work/results"
python3 -I - "$RES" "$ROUND" "$C/targets.jsonl" <<'PY'
import glob, json, sys, collections
res, rnd, tp = sys.argv[1:4]
seeds = {1: [101, 102, 103, 104], 2: [201, 202, 203, 204]}[int(rnd)]
T = [json.loads(l) for l in open(tp)]
ok = True
for P in ("d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run"):
    c = collections.Counter()
    for f in glob.glob(f"{res}/c1b_r{rnd}_{P}_L4K_*/shard*.jsonl"):
        for l in open(f):
            r = json.loads(l); c[(r["rel"], r["decl"], r["search_seed"])] += 1
    want = {(t["rel"], t["decl"], s) for t in T for s in seeds}
    miss = len(want - set(c)); dup = sum(v > 1 for v in c.values()); extra = len(set(c) - want)
    print(json.dumps({"parent": P, "round": int(rnd), "searches": sum(c.values()), "expected": len(want),
                      "missing": miss, "duplicated": dup, "extra": extra}))
    ok &= miss == 0 and dup == 0 and extra == 0
sys.exit(0 if ok else 2)
PY
TOT=0
for P in d842m_s1_run d842m_s2_run rln21m_s1_run2 rln21m_s2_run; do
  U=(); [ "$ROUND" = 2 ] && U=(--union "$C/pairs_r1_$P.jsonl")
  python3 -I "$PE_CODE/pe_c1b_pairs.py" --attempts 4 --out "$C/pairs_r${ROUND}_$P.jsonl" "${U[@]}" \
    $(ls $RES/c1b_r${ROUND}_${P}_L4K_*/shard*.jsonl) | tee "$C/pairs_r${ROUND}_$P.stats.json"
  N=$(wc -l < "$C/pairs_r${ROUND}_$P.jsonl"); TOT=$((TOT + N))
done
echo "PAIRS_TOTAL round=$ROUND $TOT"
if [ "$ROUND" = 1 ] && [ "$TOT" -lt 100 ]; then echo "STOP_RULE insufficient signal: $TOT < 100 pairs"; exit 3; fi
