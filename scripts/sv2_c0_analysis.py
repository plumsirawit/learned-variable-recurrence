#!/usr/bin/env python3
"""Science v2 C0 analysis (reports/science_v2/C_design.md §0 and §3). Writes reports/science_v2/c0_results.json.

Inputs: reports/science_v2/c0_lr_selection.json (checkpoints per family x seed) and the dev searches of
scripts/sv2_c0_eval_chain.sh in /tmp/lvr-spongn/runs_p2/dev_<tag>/auto_<run>/.

Primary outcome: Lean-verified proofs on the 710 searchable dev theorems, as a budget curve:
  pass@1 (greedy chain), S3 search coverage at B in {25, 100, 400} Lean calls (solved and stats.run <= B; the full
  search uses <= 32 x 8 = 256 policy calls, S3 re-expansion can exceed it, so S3@all is reported too), and sampled coverage (union of the
  2 seeds x 2 S3 runs).
Delta = family minus D at matched unique parameters (D4, 5.07M). Also reported against D8 (matched block applications,
10.0M), which is the comparison for gate (ii) (R and G4 use 0.51x D8's unique parameters).
Intervals: 90% hierarchical bootstrap (theorems, then seeds, then search runs). p: paired sign-flip permutation
over theorems on per-theorem solve rates. Gates (§3): (i) Delta >= 0 at some budget with upper bound > +5;
(ii) Delta vs D8 >= -3 at full budget (parameter efficiency); (iii) R: test r = 6 beats r_bar = 3 by > 3 proofs.
Stop: Delta < -5 at every budget with upper bound < 0, and (ii), (iii) fail.
"""
import glob, json, sys
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parent.parent
import os
P2 = Path(os.environ.get("P2", "/tmp/lvr-spongn/runs_p2")); RUNS = Path(os.environ.get("RUNS", "/tmp/lvr-spongn/runs_m4"))
FAM = ["D4", "D8", "R", "G4"]; BUD = [25, 100, 400]
sel = json.loads(Path(os.environ.get("SEL", REPO / "reports/science_v2/c0_lr_selection.json")).read_text())


def load(tag, run, required=True):
    d = P2 / f"dev_{tag}" / f"auto_{run}"
    rows = [json.loads(l) for f in glob.glob(f"{d}/results_*.jsonl") for l in open(f)]
    if not (d / "DONE").exists() or len(rows) != 710:
        if required:
            sys.exit(f"incomplete: {d} ({len(rows)} rows)")
        return None
    return {(r["file"], r["decl"]): r for r in rows}


def ok(r, B=None):
    return bool(r.get("verified", r["solved"])) and (B is None or r["stats"].get("run", 0) <= B)


data = {}   # data[fam][kind] = list over seeds of list over runs of row dicts
for f in FAM:
    cks = [sel[f]["s1"], sel[f]["s2"]]
    data[f] = {"p1": [[load("sv2c0_p1", c)] for c in cks],
               "s3": [[load("sv2c0_s3a", c), load("sv2c0_s3b", c)] for c in cks]}
    if f == "R":
        for r in (2, 6):
            data[f][f"r{r}"] = [[load(f"sv2c0_r{r}", c)] for c in cks]
THM = sorted(data["D4"]["s3"][0][0])
IX = {t: i for i, t in enumerate(THM)}


def mat(runs_by_seed, B=None):
    """(seeds, runs, theorems) 0/1 array."""
    return np.array([[[ok(run[t], B) for t in THM] for run in seed] for seed in runs_by_seed], dtype=float)


def point(f, kind, B=None):
    return float(mat(data[f][kind], B).sum(-1).mean())


def boot_delta(a, b, n=4000, seed=0):
    """a, b: (seeds, runs, T). Hierarchical bootstrap of mean(count_a) - mean(count_b), paired on theorems."""
    rng = np.random.default_rng(seed); T = a.shape[-1]; out = np.empty(n)
    for i in range(n):
        th = rng.integers(0, T, T)
        def m(x):
            s = rng.integers(0, x.shape[0], x.shape[0])
            return np.mean([x[j][rng.integers(0, x.shape[1], x.shape[1])][:, th].sum(-1).mean() for j in s])
        out[i] = m(a) - m(b)
    return [float(np.quantile(out, 0.05)), float(np.quantile(out, 0.95))]


def perm(a, b, n=100_000, seed=0):
    d = a.mean((0, 1)) - b.mean((0, 1)); d = d[d != 0]; obs = d.sum()
    if len(d) == 0:
        return 0.0, 1.0
    s = np.random.default_rng(seed).choice([-1.0, 1.0], size=(n, len(d))) @ d
    return float(obs), float((np.abs(s) >= abs(obs) - 1e-9).mean())


def union(f):
    return len({t for seed in data[f]["s3"] for run in seed for t in THM if ok(run[t])})


def cost(f):
    rows = [r for seed in data[f]["s3"] for run in seed for r in run.values()]
    return {"lean_calls": float(np.mean([r["stats"].get("run", 0) for r in rows])),
            "expansions": float(np.mean([r["exp"] for r in rows])), "s": float(np.mean([r["s"] for r in rows])),
            "clock_cut_frac": float(np.mean([r["s"] >= 119 for r in rows]))}


def nll(f):
    return {s: json.loads((RUNS / sel[f][s] / "result.json").read_text())["final"]["dev_nll_char"] for s in ("s1", "s2")}


def meta(f):
    d = json.loads((RUNS / sel[f]["s1"] / "result.json").read_text())
    return {"n_params": d["n_params"], "block_apps_eval": d["block_apps_eval"], "best_lr": sel[f]["best_lr"],
            "best_lr_at_edge": sel[f]["best_at_edge"]}


out = {"families": {}, "deltas": {}, "gates": {}}
for f in FAM:
    out["families"][f] = {**meta(f), "dev_nll_char": nll(f), "pass1": point(f, "p1"),
                          **{f"S3@{B}": point(f, "s3", B) for B in BUD}, "S3@all": point(f, "s3"), "sampled_union_4": union(f), "cost": cost(f)}
for f in ["R", "G4", "D8"]:
    for ref in ["D4", "D8"]:
        if f == ref:
            continue
        rec = {}
        for kind, B in [("p1", None)] + [("s3", B) for B in BUD] + [("s3", "all")]:
            BB = None if B == "all" else B
            a, b = mat(data[f][kind], BB), mat(data[ref][kind], BB)
            key = "pass1" if kind == "p1" else f"S3@{B}"
            rec[key] = {"delta": float(a.sum(-1).mean() - b.sum(-1).mean()), "ci90": boot_delta(a, b),
                        "perm": perm(a, b)}
        out["deltas"][f"{f}-{ref}"] = rec
for f in ["R", "G4"]:
    dd = out["deltas"][f"{f}-D4"]
    g1 = any(v["delta"] >= 0 and v["ci90"][1] > 5 for v in dd.values())
    g2 = out["deltas"][f"{f}-D8"]["S3@all"]["delta"] >= -3
    g3 = None
    if f == "R":
        r3 = mat([[s[0]] for s in data["R"]["s3"]]).sum(-1).mean()          # first S3 run per seed, paired with r6
        r6 = mat(data["R"]["r6"]).sum(-1).mean(); r2 = mat(data["R"]["r2"]).sum(-1).mean()
        out["families"]["R"]["depth_sweep"] = {"r2": float(r2), "r3_run_a": float(r3), "r6": float(r6),
                                               "perm_r6_minus_r3": perm(mat(data["R"]["r6"]), mat([[s[0]] for s in data["R"]["s3"]]))}
        g3 = bool(r6 - r3 > 3)
    stop = all(v["delta"] < -5 and v["ci90"][1] < 0 for v in dd.values()) and not g2 and not g3
    out["gates"][f] = {"i_delta_ge0_upper_gt5": g1, "ii_param_efficiency_vs_D8": g2, "iii_test_time_elasticity": g3,
                       "verdict": "continue" if (g1 or g2 or g3) else ("stop" if stop else "indeterminate")}
Path(os.environ.get("OUT", REPO / "reports/science_v2/c0_results.json")).write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
