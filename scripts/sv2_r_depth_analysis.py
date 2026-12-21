#!/usr/bin/env python3
"""Exploratory analysis of R's negative depth elasticity (owner request, 21 Dec 2026). NOT part of the preregistered
C0 verdict. Development data only. Reads:
  /tmp/lvr-spongn/runs_m4/rdiag/R_s{1,2}.json   (scripts/sv2_r_depth_diag.py: NLL by r, dynamics, per-example NLL)
  C0 search logs: dev_sv2c0_s3a (r = 3), dev_sv2c0_r6, dev_sv2c0_r2 (if present) for both R seeds; D4/D8/G4 S3 runs
Writes reports/science_v2/r_depth_diagnostics.json and prints a summary.

Difficulty strata are defined without using R:
  theorem level: (a) human proof length = number of human tactic records of the theorem in dev.jsonl.gz;
                 (b) initial-goal length (chars, dev_theorems.jsonl);
                 (c) empirical difficulty = number of non-R C0 S3 runs (D4, D8, G4; both seeds; runs a and b where
                     complete) that verify the theorem.
  example level (NLL): D4 (seed 1, dense, parameter-matched) per-example NLL tercile, computed here on CPU on the
                 same 2,000 examples; tactic length tercile.
"""
import glob, gzip, json, os, sys
from collections import Counter
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parent.parent
P2 = Path("/tmp/lvr-spongn/runs_p2"); RUNS = Path("/tmp/lvr-spongn/runs_m4"); DS = Path("/tmp/lvr-spongn/mathlib_ds")
sel = json.loads((REPO / "reports/science_v2/c0_lr_selection.json").read_text())
out = {}


def load_search(tag, ck):
    d = P2 / f"dev_{tag}" / f"auto_{ck}"
    if not (d / "DONE").exists():
        return None
    return {(r["file"], r["decl"]): r for f in glob.glob(f"{d}/results_*.jsonl") for r in map(json.loads, open(f))}


def ok(r):
    return bool(r.get("verified", r["solved"]))


# ---------- item 3: search cost and cutoffs by depth ----------
cost = {}
R_runs = {}
for s in ("s1", "s2"):
    ck = sel["R"][s]
    for tag, r in (("sv2c0_r2", 2), ("sv2c0_s3a", 3), ("sv2c0_r6", 6)):
        rows = load_search(tag, ck)
        if rows is None:
            continue
        R_runs[(s, r)] = rows
        v = list(rows.values())
        cost[f"{s}_r{r}"] = {
            "solved": sum(ok(x) for x in v),
            "mean_expansions": float(np.mean([x["exp"] for x in v])),
            "mean_lean_calls": float(np.mean([x["stats"].get("run", 0) for x in v])),
            "mean_candidates": float(np.mean([x["stats"].get("cand", 0) for x in v])),
            "lean_error_frac": float(sum(x["stats"].get("err", 0) for x in v) / max(1, sum(x["stats"].get("run", 0) for x in v))),
            "mean_wall_s": float(np.mean([x["s"] for x in v])),
            "clock_cut_frac": float(np.mean([x["s"] >= 119 for x in v])),
            "clock_cut_frac_unsolved": float(np.mean([x["s"] >= 119 for x in v if not ok(x)] or [0])),
            "mean_wall_s_solved": float(np.mean([x["s"] for x in v if ok(x)] or [0])),
        }
out["search_cost_by_depth"] = cost

# expansion-matched: theorems verified within k expansions (search overhead vs model quality). "exp" of a solved
# record = expansions used when the proof was found. Also wall-clock-matched: verified within t seconds.
em_ = {}
for (s, r), rows in sorted(R_runs.items()):
    v = list(rows.values())
    em_[f"{s}_r{r}"] = {"by_expansions": {k: sum(ok(x) and x["exp"] <= k for x in v) for k in (1, 2, 4, 8, 12, 16, 24)},
                        "by_seconds": {t: sum(ok(x) and x["s"] <= t for x in v) for t in (5, 10, 20, 40, 60, 90, 120)}}
out["matched_budget"] = em_

# ---------- item 4a: theorem-level strata ----------
plen = Counter()
with gzip.open(DS / "dev.jsonl.gz", "rt") as f:
    for line in f:
        r = json.loads(line); plen[(r["file"], r["decl"])] += 1
glen = {(r["file"], r["decl"]): len(r["goal"]) for r in map(json.loads, open(DS / "dev_theorems.jsonl"))}
nonR = []
for fam in ("D4", "D8", "G4"):
    for s in ("s1", "s2"):
        for tag in ("sv2c0_s3a", "sv2c0_s3b"):
            rows = load_search(tag, sel[fam][s])
            if rows is not None:
                nonR.append(rows)
out["n_nonR_runs"] = len(nonR)
thms = sorted(next(iter(R_runs.values())).keys())
emp = {t: sum(ok(x[t]) for x in nonR) for t in thms}


def strata(name, key, edges, labels):
    res = {}
    for lab, (lo, hi) in zip(labels, edges):
        T = [t for t in thms if lo <= key(t) < hi]
        row = {"n": len(T)}
        for (s, r), rows in sorted(R_runs.items()):
            row[f"{s}_r{r}"] = sum(ok(rows[t]) for t in T)
        res[lab] = row
    out[f"strata_{name}"] = res


q = lambda vals, ps: [float(np.quantile(vals, p)) for p in ps]
strata("human_proof_len", lambda t: plen.get(t, 0), [(0, 2), (2, 4), (4, 1e9)], ["1 tactic", "2-3 tactics", "4+ tactics"])
gl = [glen.get(t, 0) for t in thms]; a, b = q(gl, [1 / 3, 2 / 3])
strata("goal_len", lambda t: glen.get(t, 0), [(0, a), (a, b), (b, 1e9)], ["short", "mid", "long"])
n = len(nonR)
strata("empirical_nonR", lambda t: emp[t], [(0, 1), (1, max(2, n // 2 + 1)), (max(2, n // 2 + 1), n + 1)],
       ["solved_by_none", f"solved_by_1-{max(1, n // 2)}", f"solved_by_{max(2, n // 2 + 1)}+"])

# gained / lost per theorem, r6 vs r3 and r2 vs r3, per seed
gl_ = {}
for s in ("s1", "s2"):
    for r in (2, 6):
        if (s, r) in R_runs and (s, 3) in R_runs:
            A, B = R_runs[(s, r)], R_runs[(s, 3)]
            gain = [t for t in thms if ok(A[t]) and not ok(B[t])]; lost = [t for t in thms if ok(B[t]) and not ok(A[t])]
            gl_[f"{s}_r{r}_vs_r3"] = {"gained": len(gain), "lost": len(lost),
                                      "gained_mean_emp": float(np.mean([emp[t] for t in gain] or [np.nan])),
                                      "lost_mean_emp": float(np.mean([emp[t] for t in lost] or [np.nan])),
                                      "gained_mean_plen": float(np.mean([plen.get(t, 0) for t in gain] or [np.nan])),
                                      "lost_mean_plen": float(np.mean([plen.get(t, 0) for t in lost] or [np.nan]))}
out["gained_lost"] = gl_

# ---------- items 1, 4b, 5: NLL by r, example strata, dynamics ----------
diag = {}
for s in ("s1", "s2"):
    p = RUNS / "rdiag" / f"R_{s}.json"
    if p.exists():
        diag[s] = json.loads(p.read_text())
if diag:
    import torch, torch.nn.functional as F
    sys.argv = [sys.argv[0]]; sys.path.insert(0, str(REPO / "scripts"))
    import train_tacgen as TG
    torch.set_num_threads(16)
    d4 = RUNS / sel["D4"]["s1"]; sp = json.loads((d4 / "result.json").read_text())["spec"]
    TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX)
    vocab = json.loads((d4 / "vocab.json").read_text())
    m = TG.model_from_spec(sp, len(vocab) + 4, vocab); m.load_state_dict(torch.load(d4 / "weights.pt", map_location="cpu")); m.eval()
    import random
    dv = TG.load("dev", sp["track"]); drng = random.Random(7); idx = drng.sample(range(len(dv)), min(2000, len(dv)))
    exs = [TG.encode(*dv[i], vocab) for i in idx]; chars = [len(dv[i][1]) + 1 for i in idx]
    d4nll = []
    with torch.no_grad():
        for k in range(0, len(exs), 16):
            ids, tgt = TG.batchify(exs[k:k + 16], torch.device("cpu"))
            lg = m(ids).float()
            l = F.cross_entropy(lg.view(-1, lg.shape[-1]), tgt.view(-1), ignore_index=-100, reduction="none").view(tgt.shape)
            d4nll.extend(((l * (tgt != -100)).sum(1)).tolist())
    d4nll = np.array(d4nll) / np.array(chars)
    out["D4_s1_nll_same_subset"] = float((d4nll * np.array(chars)).sum() / sum(chars))
    t1, t2 = np.quantile(d4nll, [1 / 3, 2 / 3])
    tl = np.array(chars); u1, u2 = np.quantile(tl, [1 / 3, 2 / 3])
    for s, d in diag.items():
        rs = sorted(int(r) for r in d["nll_by_r"])
        pe = {int(r): np.array(v) for r, v in d["per_example"].items()}
        w = np.array(d["tac_chars"])
        rec = {"nll_by_r": {r: d["nll_by_r"][str(r)] for r in rs}, "train_logged_nll": d["train_logged_nll"],
               "argmin_r": min(rs, key=lambda r: d["nll_by_r"][str(r)]), "dyn": d["dyn"], "norm": d["norm"]}
        best_r = np.stack([pe[r] for r in rs]).argmin(0) + rs[0]
        rec["oracle_best_r_nll_1to6"] = float((np.stack([pe[r] for r in rs if r <= 6]).min(0) * w).sum() / w.sum())
        rec["per_example_best_r_hist"] = {int(k): int(v) for k, v in zip(*np.unique(best_r, return_counts=True))}
        for name, key, (lo1, lo2) in (("D4_nll_tercile", d4nll, (t1, t2)), ("tactic_len_tercile", tl, (u1, u2))):
            st = {}
            for lab, mask in (("easy/short", key < lo1), ("mid", (key >= lo1) & (key < lo2)), ("hard/long", key >= lo2)):
                st[lab] = {r: float((pe[r][mask] * w[mask]).sum() / w[mask].sum()) for r in rs}
                st[lab]["n"] = int(mask.sum())
            rec[f"nll_by_r_{name}"] = st
        out[f"R_{s}"] = rec
(REPO / "reports/science_v2/r_depth_diagnostics.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
print(json.dumps({k: v for k, v in out.items() if not k.startswith("R_")}, indent=1, default=float)[:4000])
for s in ("s1", "s2"):
    if f"R_{s}" in out:
        o = out[f"R_{s}"]
        print(s, "argmin_r", o["argmin_r"], {r: round(v, 4) for r, v in o["nll_by_r"].items()})
        for k in ("nll_by_r_D4_nll_tercile", "nll_by_r_tactic_len_tercile"):
            for lab, v in o[k].items():
                print("  ", k, lab, {r: round(x, 3) for r, x in v.items() if r in (1, 2, 3, 4, 6, 8, 12)}, "n", v["n"])
        print("   dyn rel_step", {t: round(v["rel_step"], 3) for t, v in o["dyn"].items()})
        print("   dyn rel_2step", {t: round(v["rel_2step"], 3) for t, v in o["dyn"].items()})
        print("   norm", {t: round(v, 1) for t, v in o["norm"].items()})
        print("   best-r hist", o["per_example_best_r_hist"])
