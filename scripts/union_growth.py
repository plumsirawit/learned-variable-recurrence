"""Union growth of verified dev proofs over independent search runs (19 Dec): is repeated sampling the main lever?
All runs: harness v2 (prefix states), +auto, M4 settings, 710 dev theorems. Reports per-run counts, the expected union
after r runs (mean over run orderings), pairwise Jaccard, and solve-frequency histogram."""
import glob, itertools, json, random, sys
P2 = "/tmp/lvr-spongn/runs_p2"
RUNS = {
    "C": ["dev_rtok/auto_rtok_C_lr0.001", "dev_rtok_noise/auto_rtok_C_lr0.001", "dev_rtok_rep3/auto_rtok_C_lr0.001"],
    "CP": ["dev_rtok_s2/auto_rtok_CP_lr0.001", "dev_rtok_rep2/auto_rtok_CP_lr0.001", "dev_rtok_rep3/auto_rtok_CP_lr0.001"],
    "mix": ["dev_rtok_s2mix/auto_rtok_C_lr0.001"],
    "S16P": ["dev_rtok/auto_rtok_S16P_lr0.001", "dev_rtok_rep2/auto_rtok_S16P_lr0.001", "dev_rtok_rep3/auto_rtok_S16P_lr0.001"],
    "v1": ["dev_hv2/auto_tg_auto_v1"], "P2C": ["dev_hv2/auto_p2C_auto_lr0.0003"], "EI2": ["dev_hv2/auto_p2EI2_auto_lr5e-05"],
}
def load(d):
    s, n = set(), 0
    for f in glob.glob(f"{P2}/{d}/results_*.jsonl"):
        for l in open(f):
            r = json.loads(l); n += 1
            if r.get("verified", r["solved"]): s.add((r["file"], r["decl"]))
    assert n == 710, (d, n)
    return s
S = {a: [load(d) for d in ds] for a, ds in RUNS.items()}
allr = [(a, i, s) for a, v in S.items() for i, s in enumerate(v)]
print("runs:", {a: [len(s) for s in v] for a, v in S.items()})
def growth(sets, reps=2000):
    rng = random.Random(0); acc = [0.0] * len(sets)
    for _ in range(reps):
        o = sets[:]; rng.shuffle(o); u = set()
        for i, s in enumerate(o): u |= s; acc[i] += len(u)
    return [round(x / reps, 1) for x in acc]
char = [s for a in ("C", "CP", "mix") for s in S[a]]
print("char family (C,CP,mix; 7 runs) expected union after r runs:", growth(char))
print("all 13 runs:", growth([s for _, _, s in allr]))
print("S16P 3 runs:", growth(S["S16P"]))
J = [len(a & b) / len(a | b) for a, b in itertools.combinations(S["C"], 2)]
print("Jaccard between C runs:", [round(j, 2) for j in J])
from collections import Counter
cnt = Counter(t for s in char for t in s)
print("char family solve-frequency histogram (#runs of 7 -> #theorems):", sorted(Counter(cnt.values()).items()))
U = set().union(*[s for _, _, s in allr])
print("ever solved by any of 13 runs:", len(U), "of 710")
