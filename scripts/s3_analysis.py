"""S3 final analysis (pre-registered in reports/prover/s3_reexpand_protocol.md): R=2 S3 runs vs R=3 C runs.
Writes reports/prover/s3_final.json."""
import glob, json, sys
import numpy as np
sys.path.insert(0, "scripts")
P2 = "/tmp/lvr-spongn/runs_p2"
S3 = ["dev_s3_rx1/auto_rtok_C_lr0.001", "dev_s3_rx2/auto_rtok_C_lr0.001"]
C = ["dev_rtok/auto_rtok_C_lr0.001", "dev_rtok_noise/auto_rtok_C_lr0.001", "dev_rtok_rep3/auto_rtok_C_lr0.001"]


def load(d):
    rows = [json.loads(l) for f in glob.glob(f"{P2}/{d}/results_*.jsonl") for l in open(f)]
    assert len(rows) == 710 and glob.glob(f"{P2}/{d}/DONE"), d
    return rows


def solved(rows):
    return {(r["file"], r["decl"]) for r in rows if r.get("verified", r["solved"])}


def cost(rows):
    return dict(exp=np.mean([r["exp"] for r in rows]), lean=np.mean([r["stats"]["run"] for r in rows]),
                s=np.mean([r["s"] for r in rows]), maxs=sum(r["s"] >= 119 for r in rows))


R = {d: load(d) for d in S3 + C}
sets = {d: solved(R[d]) for d in R}
thms = sorted(set().union(*sets.values())); ix = {t: i for i, t in enumerate(thms)}


def rate(ds):
    v = np.zeros(len(thms))
    for d in ds:
        for t in sets[d]: v[ix[t]] += 1
    return v / len(ds)


def perm(a, b, n=200_000, seed=0):
    d = rate(a) - rate(b); d = d[d != 0]; obs = d.sum()
    s = np.random.default_rng(seed).choice([-1.0, 1.0], size=(n, len(d))) @ d
    return float(obs), float((np.abs(s) >= abs(obs) - 1e-9).mean())


def exp_union(ds, r, reps=4000, seed=0):
    rng = np.random.default_rng(seed); out = []
    for _ in range(reps):
        pick = rng.choice(len(ds), size=r, replace=False)
        out.append(len(set().union(*[sets[ds[i]] for i in pick])))
    return float(np.mean(out))


out = {"S3": {d: len(sets[d]) for d in S3}, "C": {d: len(sets[d]) for d in C}}
out["S3_mean"] = np.mean([len(sets[d]) for d in S3]); out["C_mean"] = np.mean([len(sets[d]) for d in C])
out["S3_pass2"] = len(sets[S3[0]] | sets[S3[1]]); out["C_pass3"] = len(set().union(*[sets[d] for d in C]))
out["C_union2"] = exp_union(C, 2)
out["S3_jaccard"] = len(sets[S3[0]] & sets[S3[1]]) / out["S3_pass2"]
out["perm_S3_minus_C"] = perm(S3, C)
out["cost"] = {d: {k: float(v) for k, v in cost(R[d]).items()} for d in R}
cs = np.mean([out["cost"][d]["lean"] for d in C]); ss = np.mean([out["cost"][d]["lean"] for d in S3])
out["lean_ratio"] = float(ss / cs)
out["S3_only_vs_allC"] = len((sets[S3[0]] | sets[S3[1]]) - set().union(*[sets[d] for d in C]))
out["allC_only_vs_S3"] = len(set().union(*[sets[d] for d in C]) - (sets[S3[0]] | sets[S3[1]]))
json.dump(out, open("reports/prover/s3_final.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
