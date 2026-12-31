#!/usr/bin/env python3
"""F3 verdicts (F3_optimizer_schedule_spec.md §3) from fo_jobs.py `summary` output (aggregates only).
Written 31 Dec 2026 ~23:00 CET by Science (Fred, swart) before the F3 aggregates were seen.
Value per run: R-LN-inj -> depth-sweep NLL at r = 3 (nll_by_r["3"]); D4 -> trainer final dev_nll_char.
AdamW + cosine cells are F1 B (fo1_B_<arch>_s<seed>) when the AdamW grid winner is 1e-3 (shared, spec).
Rules (threshold 0.005, both seeds): "Muon helps" if BOTH Muon cells (cosine, warmdown) are below their AdamW twins;
"hurts" mirror. "Warmdown helps" likewise vs the cosine twins (both optimizers). "Different in R": sign of the Muon
effect differs between R-LN-inj and D4 in both seeds. Adoption needs "helps" in both architectures.
Usage: f3_verdict.py fo_summary.json"""
import json, sys
S = json.load(open(sys.argv[1])); TH = 0.005


def val(arch, opt, sch, s):
    n = f"fo1_B_{arch}_s{s}" if (opt, sch) == ("adamw", "cosine") and f"fo3_adamw_cosine_{arch}_s{s}" not in S \
        else f"fo3_{opt}_{sch}_{arch}_s{s}"
    r = S.get(n)
    if r is None: return None, n
    if arch == "rinj" and r.get("nll_by_r"):
        nb = r["nll_by_r"]; v = nb.get("3", nb.get(3))
        return v, n
    return r["dev_nll_char"], n


out = {"cells": {}, "skipped_steps": {}, "selection": S.get("_selection")}
for arch in ("rinj", "d4"):
    for opt in ("adamw", "muon"):
        for sch in ("cosine", "warmdown"):
            for s in (1, 2):
                v, n = val(arch, opt, sch, s); out["cells"][f"{arch}/{opt}/{sch}/s{s}"] = (n, v)
                if n in S: out["skipped_steps"][n] = S[n].get("skipped")


def rule(arch, a, b, axis):
    """Differences a - b for both twins and seeds; axis 'opt' (a,b optimizers) or 'sch' (a,b schedules)."""
    d = []
    for other in (("cosine", "warmdown") if axis == "opt" else ("adamw", "muon")):
        for s in (1, 2):
            if axis == "opt": x, y = val(arch, a, other, s)[0], val(arch, b, other, s)[0]
            else: x, y = val(arch, other, a, s)[0], val(arch, other, b, s)[0]
            d.append(None if x is None or y is None else round(x - y, 5))
    if None in d: return {"diffs": d, "verdict": "incomplete"}
    return {"diffs": d, "verdict": "helps" if all(v < -TH for v in d) else "hurts" if all(v > TH for v in d)
            else "no detectable difference"}


for arch in ("rinj", "d4"):
    out[f"muon_vs_adamw_{arch}"] = rule(arch, "muon", "adamw", "opt")
    out[f"warmdown_vs_cosine_{arch}"] = rule(arch, "warmdown", "cosine", "sch")
mr, md = out["muon_vs_adamw_rinj"]["diffs"], out["muon_vs_adamw_d4"]["diffs"]
if None not in mr + md:
    out["different_in_R"] = all((a > 0) != (b > 0) for a, b in zip(mr, md))
for k in ("muon", "warmdown"):
    v = [out[f"{k}_vs_{'adamw' if k == 'muon' else 'cosine'}_{a}"]["verdict"] for a in ("rinj", "d4")]
    out[f"adopt_{k}"] = v == ["helps", "helps"]
print(json.dumps(out, indent=1))
