#!/usr/bin/env python3
"""Programme C: variance components and power from existing dev searches (C0 S3 two repeats per checkpoint, 2
training seeds per arm; R-LN; B2 A0 seeded D4 at 600 s). Budgets 8 and 32 expansions (prefix of the 32 run).
Components on solve COUNTS out of 710:
  search  (same checkpoint, repeat a vs b):           var_s = mean_s (a - b)^2 / 2
  train   (checkpoint means, beyond search noise):    var_t = (m1 - m2)^2 / 2 - var_s / 2   (pooled over arms)
  theorem (paired per-theorem differences, file-clustered bootstrap of the arm contrast)
Writes reports/science_v2/programme_c/power.json. Aggregates only."""
import glob, json, math, random
from pathlib import Path
import numpy as np
REPO = Path(__file__).resolve().parent.parent
P2 = Path("/tmp/lvr-spongn/runs_p2")
RUNS = {}
for a, lr in (("D4", "0.001"), ("D8", "0.003"), ("R", "0.001"), ("G4", "0.001")):
    for s in ("s1", "s2"):
        for rep in "ab":
            RUNS[(a, s, rep)] = P2 / f"dev_sv2c0_s3{rep}" / f"auto_sv2c0_{a}_lr{lr}_{s}"
for s in ("s1", "s2"):
    for rep in "ab":
        RUNS[("RLN", s, rep)] = P2 / f"dev_rln_s3{rep}" / f"auto_rln_s1_R_ln_lr0.001_{s}"
B2 = Path("/tmp/lvr-spongn/runs_b2/eval")
for s, n in (("s1", 1), ("s2", 2)):
    for rep, sd in (("a", 11), ("b", 12)):
        d = B2 / f"A0_D4s{n}_sd{sd}"
        if (d / "DONE").exists():
            RUNS[("D4b2", s, rep)] = d
rec = {}
for k, d in RUNS.items():
    rows = {}
    for f in glob.glob(str(d / "results_*.jsonl")):
        for r in map(json.loads, open(f)):
            rows[(r["file"], r["decl_line"] if "decl_line" in r else r["decl"])] = r
    rec[k] = rows
ids = sorted(set.intersection(*[set(v) for v in rec.values()]))
files = sorted({i[0] for i in ids}); fidx = {f: j for j, f in enumerate(files)}
F = np.array([fidx[i[0]] for i in ids])
def mat(k, B):
    return np.array([bool(rec[k][i].get("verified", rec[k][i]["solved"])) and rec[k][i]["exp"] <= B for i in ids], float)
arms = sorted({k[0] for k in rec})
out = {"n_theorems": len(ids), "n_files": len(files), "arms": arms, "budgets": {}}
rng = np.random.default_rng(0)
for B in (8, 32):
    X = {k: mat(k, B) for k in rec}
    tot = {f"{a}_{s}{r}": int(X[(a, s, r)].sum()) for (a, s, r) in X}
    vs, vt = [], []
    for a in arms:
        if (a, "s2", "b") not in X:
            continue
        c = {(s, r): X[(a, s, r)].sum() for s in ("s1", "s2") for r in "ab"}
        vsa = np.mean([(c[(s, "a")] - c[(s, "b")]) ** 2 / 2 for s in ("s1", "s2")])
        m1, m2 = (c[("s1", "a")] + c[("s1", "b")]) / 2, (c[("s2", "a")] + c[("s2", "b")]) / 2
        vs.append(vsa); vt.append((m1 - m2) ** 2 / 2 - vsa / 2)
    var_s, var_t = float(np.mean(vs)), float(np.mean(vt))
    # theorem-sampling variance of an arm contrast (file-clustered bootstrap), averaged over C0 arm pairs
    th = []
    c0 = [a for a in arms if a in ("D4", "D8", "R", "G4", "RLN")]
    for i in range(len(c0)):
        for j in range(i + 1, len(c0)):
            da = sum(X[(c0[i], s, r)] for s in ("s1", "s2") for r in "ab") / 4
            db = sum(X[(c0[j], s, r)] for s in ("s1", "s2") for r in "ab") / 4
            d = da - db; fs = np.bincount(F, weights=d, minlength=len(files))
            bs = [fs[rng.integers(0, len(files), len(files))].sum() for _ in range(2000)]
            th.append(float(np.var(bs)))
    var_th = float(np.mean(th))
    # SE of a two-arm contrast with nt training seeds and ns search seeds per arm
    def se(nt, ns, theorem=True):
        v = 2 * (max(var_t, 0) / nt + var_s / (nt * ns))
        return math.sqrt(v + (var_th if theorem else 0))
    z = 1.2816
    def power_ni(delta, margin, s):
        return 0.5 * (1 + math.erf(((delta + margin) / s - z) / math.sqrt(2)))
    def power_sup(delta, thr, s):          # Prob(estimate >= thr and lower 90% bound > 0)
        crit = max(thr, z * s)
        return 0.5 * (1 + math.erf(((delta - crit) / s) / math.sqrt(2)))
    designs = {}
    for nt, ns in ((2, 2), (3, 2), (2, 4), (4, 2)):
        for th_on in (False, True):
            s = se(nt, ns, th_on)
            designs[f"t{nt}_s{ns}_{'pop' if th_on else 'panel'}"] = {
                "se": s, "mde80_two_sided_90": (1.645 + 0.8416) * s,
                "ni_margin5_power_true0": power_ni(0, 5, s), "ni_margin5_power_true-2": power_ni(-2, 5, s),
                "sup5_power_true5": power_sup(5, 5, s), "sup5_power_true8": power_sup(8, 5, s),
                "sup5_false_pos_true0": power_sup(0, 5, s)}
    out["budgets"][B] = {"totals": tot, "var_search": var_s, "sd_search": math.sqrt(var_s), "var_train_beyond_search": var_t,
                         "sd_train": math.sqrt(max(var_t, 0)), "per_arm_var_search": vs, "per_arm_var_train": vt,
                         "var_theorem_contrast": var_th, "sd_theorem_contrast": math.sqrt(var_th), "designs": designs}
(REPO / "reports/science_v2/programme_c/power.json").write_text(json.dumps(out, indent=1) + "\n")
for B, v in out["budgets"].items():
    print(B, {k: round(v[k], 2) for k in ("sd_search", "sd_train", "sd_theorem_contrast")})
    for k, d in v["designs"].items():
        print("  ", k, {a: round(b, 2) for a, b in d.items()})
