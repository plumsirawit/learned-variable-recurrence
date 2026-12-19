"""R-tok Amendment 3: repeated dev searches per arm -> mean verified, pass@R, paired sign-flip permutation test.
Usage: rtok_rep_analysis.py [--json out.json]. Arms and run dirs are listed in ARMS below (missing runs are skipped)."""
import glob
import json
import sys

import numpy as np

P2 = "/tmp/lvr-spongn/runs_p2"
ARMS = {
    "C": ["dev_rtok/auto_rtok_C_lr0.001", "dev_rtok_noise/auto_rtok_C_lr0.001", "dev_rtok_rep3/auto_rtok_C_lr0.001"],
    "S16P": ["dev_rtok/auto_rtok_S16P_lr0.001", "dev_rtok_rep2/auto_rtok_S16P_lr0.001",
             "dev_rtok_rep3/auto_rtok_S16P_lr0.001"],
    "CP": [],                                   # filled from the pick log below
    "S16": ["dev_rtok/auto_rtok_S16_lr0.0003"],
    "B16": ["dev_rtok/auto_rtok_B16_lr0.0003"],
    "mix": ["dev_rtok_s2mix/auto_rtok_C_lr0.001"],
}
try:
    best = [l.split()[-1] for l in open("/tmp/lvr-spongn/runs_m4/rtok_pick.log") if "CP pick" in l][-1].split("/")[-1]
    ARMS["CP"] = [f"dev_rtok_s2/auto_{best}", f"dev_rtok_rep2/auto_{best}", f"dev_rtok_rep3/auto_{best}"]
except (IndexError, FileNotFoundError):
    pass


def run(d):
    d = f"{P2}/{d}"
    if not glob.glob(d + "/DONE"):
        return None
    out, n = set(), 0
    for f in glob.glob(d + "/results_*.jsonl"):
        for line in open(f):
            r = json.loads(line); n += 1
            if r.get("verified", r["solved"]):
                out.add((r["file"], r["decl"]))
    return out if n == 710 else None


runs = {a: [s for s in map(run, ds) if s is not None] for a, ds in ARMS.items()}
runs = {a: v for a, v in runs.items() if v}
thms = sorted(set().union(*[s for v in runs.values() for s in v]))
ix = {t: i for i, t in enumerate(thms)}


def frac(a):
    v = np.zeros(len(thms))
    for s in runs[a]:
        for t in s:
            v[ix[t]] += 1
    return v / len(runs[a])                     # per-theorem solve rate (unsolved-everywhere theorems add 0)


def perm(a, b, n=100_000, seed=0):
    d = frac(a) - frac(b); d = d[d != 0]
    obs = d.sum(); rng = np.random.default_rng(seed)
    s = rng.choice([-1.0, 1.0], size=(n, len(d))) @ d
    return obs, float((np.abs(s) >= abs(obs) - 1e-9).mean())


res = {}
for a, v in runs.items():
    res[a] = {"R": len(v), "per_run": [len(s) for s in v], "mean": float(np.mean([len(s) for s in v])),
              "pass@R": len(set().union(*v))}
    print(f"{a:5s} R={len(v)} runs={res[a]['per_run']} mean={res[a]['mean']:.1f} pass@R={res[a]['pass@R']}")
pairs = [("C", "S16P"), ("C", "CP"), ("CP", "S16P"), ("S16P", "S16"), ("C", "mix"), ("C", "S16"), ("C", "B16")]
res["tests"] = {}
for a, b in pairs:
    if a in runs and b in runs:
        obs, p = perm(a, b)
        res["tests"][f"{a}-{b}"] = {"mean_diff": obs, "p": p, "R": [len(runs[a]), len(runs[b])]}
        print(f"{a} - {b}: mean diff {obs:+.1f} proofs, sign-flip p = {p:.4f} (R {len(runs[a])}/{len(runs[b])})")
if "--json" in sys.argv:
    json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
