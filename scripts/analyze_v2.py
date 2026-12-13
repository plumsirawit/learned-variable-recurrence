#!/usr/bin/env python3
"""Phase v2-A analysis: per-task tables (dev splits, macro over difficulty) and the preregistered
hypothesis tests H2a/H2b/H2c with paired stratified bootstrap CIs (per seed).
Writes reports/v2A_results.md.  Safe to run while runs are in progress (uses finished runs only).
With argument `test` (needs LVR_OPEN_TEST=1 and scripts/run_test_v2.sh done): same tables and tests on
the sealed test splits, written to reports/v2A_test_results.md."""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

TEST = len(sys.argv) > 1 and sys.argv[1] == "test"
SP = "test" if TEST else "dev"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.resources import REPO, ROOT  # noqa: E402
from lvr.stats import paired_bootstrap  # noqa: E402
from lvr import bench_v2 as B  # noqa: E402


def load_pe(s):
    if not TEST:
        npz = ROOT / "runs_v2" / s["name"] / "dev_per_example.npz"
        return dict(np.load(npz)) if npz.exists() else None
    pe = {}
    for sp in ("test_iid", "test_ood", "test_far"):
        f = ROOT / "runs_v2" / s["name"] / f"{sp}_correct.npy"
        if f.exists():
            pe["dev" + sp[4:]] = np.load(f)
            pe["dev" + sp[4:] + "_diff"] = B.load(sp, s["task"])["difficulty"]
    return pe or None

runs = {}
for f in sorted((REPO / "reports" / "v2_runs").glob("v2A_*.json")):
    r = json.loads(f.read_text())
    s = r["spec"]
    key = (s["task"], s["model"] + ("_long" if s.get("steps", 6000) > 6000 else ""), s["arm"], s["seed"])
    runs[key] = {"res": r, "pe": load_pe(s)}


def macro_d(c, d):
    return float(np.mean([c[d == v].mean() for v in np.unique(d)]))


out = [f"# Phase v2-A results ({SP} splits, macro EM over difficulty; auto-generated)", ""]
for task in (1, 2, 3, 4):
    keys = sorted(k for k in runs if k[0] == task)
    if not keys:
        continue
    out += [f"## T{task}", "", f"| model | arm | seed | {SP} IID | {SP} OOD | {SP} far | OOD by difficulty |", "|---|---|---|---|---|---|---|"]
    for k in keys:
        r = runs[k]["res"]
        pe = runs[k]["pe"]
        iid = macro_d(pe["dev_iid"], pe["dev_iid_diff"]) if pe is not None else r["dev_iid"]
        ood = macro_d(pe["dev_ood"], pe["dev_ood_diff"]) if pe is not None else r["dev_ood"]
        far = (macro_d(pe["dev_far"], pe["dev_far_diff"]) if pe is not None and "dev_far" in pe else None)
        out.append(f"| {k[1]} | {k[2]} | {k[3]} | {iid:.3f} | {ood:.3f} | {'' if far is None else f'{far:.3f}'} | { {int(v): round(float(pe['dev_ood'][pe['dev_ood_diff'] == v].mean()), 3) for v in np.unique(pe['dev_ood_diff'])} if pe is not None else r['dev_ood_by_d']} |")
    out.append("")


def test(task, a, b, seed, split="dev_ood"):
    ka, kb = (task, *a, seed), (task, *b, seed)
    if ka not in runs or kb not in runs or runs[ka]["pe"] is None or runs[kb]["pe"] is None:
        return None
    pa, pb = runs[ka]["pe"], runs[kb]["pe"]
    d = pa[split + "_diff"]
    assert (d == pb[split + "_diff"]).all()
    return paired_bootstrap(pa[split], pb[split], d, np.zeros_like(d))


out += ["## Preregistered hypotheses (per seed; paired stratified bootstrap, 95% CI)", ""]
verdict = defaultdict(list)
for task in (1, 4):
    for seed in (17, 18, 19):
        for ref in (("U", "ans"), ("I", "ans")):
            t = test(task, ("I", "trace"), ref, seed)
            if t is None:
                continue
            ok = t["diff"] >= 0.10 and t["lo"] > 0
            verdict[("H2a", task, ref)].append(ok)
            out.append(f"- H2a T{task} s{seed}: I-trace − {ref[0]}-{ref[1]} OOD = {t['diff']:+.3f} "
                       f"[{t['lo']:+.3f}, {t['hi']:+.3f}] → {'PASS' if ok else 'fail'}")
for task in (1, 2, 4):
    for seed in (17, 18, 19):
        t = test(task, ("I", "ans"), ("U", "ans"), seed)
        if t is None:
            continue
        ok = abs(t["diff"]) <= 0.05
        verdict[("H2b", task)].append(ok)
        out.append(f"- H2b T{task} s{seed}: I-ans − U-ans OOD = {t['diff']:+.3f} [{t['lo']:+.3f}, {t['hi']:+.3f}] "
                   f"→ {'within 5 pts' if ok else 'differs'}")
for seed in (17, 18, 19):
    k = (2, "I", "trace", seed)
    if k in runs and runs[k]["pe"] is not None:
        pe = runs[k]["pe"]
        ood = macro_d(pe["dev_ood"], pe["dev_ood_diff"])
        verdict[("H2c",)].append(ood < 0.20)
        out.append(f"- H2c T2 s{seed}: I-trace OOD = {ood:.3f} → {'< 20% (as predicted)' if ood < 0.20 else '>= 20%'}")
out += ["", "### Summary (seeds passing / available)", ""]
for k, v in sorted(verdict.items(), key=str):
    out.append(f"- {k}: {sum(v)}/{len(v)}" + ("  ← H2a criterion met (≥2 of 3 seeds)" if k[0] == "H2a" and sum(v) >= 2 else ""))
(REPO / "reports" / ("v2A_test_results.md" if TEST else "v2A_results.md")).write_text("\n".join(out) + "\n")
print("\n".join(out))
