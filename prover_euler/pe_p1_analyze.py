"""Probe 1 Part B aggregates (probe1_rsweep_spec.md section 4): per checkpoint and r, verified solves; paired delta vs
r = 3 by theorem (exact two-sided McNemar on discordants; r = 3 from the parity cell / C1b parent reference re-score
on the same harness, where held); pooled per architecture; cost: measured GPU-s per cell (sacct elapsed of the 2080 Ti
cell) per expansion, relative to the same checkpoint's r = 3 cell (else r = 1), next to (2 + 2r)/8; failure modes from
the harness records: cold-verification failures, clock cuts (search wall >= 1,790 s), frontier exhausted before the
budget, candidates per expansion (distinct valid tactics the driver tried), tactic errors and timeouts per candidate.
Usage: pe_p1_analyze.py RESULTS CELL_ELAPSED.json"""
import glob, json, sys
from math import comb
res, el = sys.argv[1], json.load(open(sys.argv[2]))
CK = ("rln21m_s1_run2", "rln21m_s2_run", "rln42m_s1_run", "rln42m_s2_run"); RS = (1, 2, 3, 4, 6, 8, 12)
REF3 = {"rln21m_s1_run2": "p1_parity_r3_rln21m_s1_run2", "rln21m_s2_run": "c1b_ref_parent_rln21m_s2_run",
        "rln42m_s1_run": "p1_r3_rln42m_s1_run", "rln42m_s2_run": "p1_r3_rln42m_s2_run"}
def tag(c, r): return REF3[c] if r == 3 else f"p1_r{r}_{c}"
def load(t):
    rs = {x["rel"]: x for f in glob.glob(f"{res}/{t}/shard*.jsonl") for x in map(json.loads, open(f))}
    return rs if len(rs) == 244 else None
def p2(b, c):
    n = b + c; k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
out = {"cells": {}, "pooled": {}}
D = {(c, r): load(tag(c, r)) for c in CK for r in RS}
for c in CK:
    base = D[(c, 3)]; cost_ref = 3 if (base and tag(c, 3) in el) else 1
    for r in RS:
        d = D[(c, r)]
        if d is None:
            out["cells"][f"{c}|r{r}"] = "not run"; continue
        v = {k: bool(x.get("verified")) for k, x in d.items()}; X = list(d.values())
        exp = sum(x["expansions"] for x in X); cand = sum(x["candidates_tried"] for x in X)
        row = {"verified": sum(v.values()), "solved_repl": sum(x["solved_at"] is not None for x in X),
               "cold_fail": sum(x["solved_at"] is not None and not x.get("verified") for x in X),
               "clock_cut": sum(x["wall_s"] >= 1790 for x in X),
               "frontier_exhausted": sum(x["solved_at"] is None and x["expansions"] < 8 and x["wall_s"] < 1790 for x in X),
               "expansions": exp, "cand_per_exp": round(cand / max(exp, 1), 3),
               "tactic_errors_per_cand": round(sum(x["errors"] for x in X) / max(cand, 1), 4),
               "timeouts_per_cand": round(sum(x["timeouts"] for x in X) / max(cand, 1), 4),
               "errors_records": sum(x["faults"].get("driver_death", 0) > 0 for x in X),
               "flops_rel_r3": round((2 + 2 * r) / 8, 3)}
        if base is not None and r != 3:
            bv = {k: bool(x.get("verified")) for k, x in base.items()}
            b = sum(v[k] and not bv[k] for k in v); cc = sum(bv[k] and not v[k] for k in v)
            row.update({"delta_vs_r3": b - cc, "b_only_r": b, "c_only_r3": cc, "p_two_sided": round(p2(b, cc), 4)})
        t = tag(c, r)
        if t in el:
            row["gpu_s_cell"] = el[t]; row["gpu_s_per_exp"] = round(el[t] / max(exp, 1), 3)
        out["cells"][f"{c}|r{r}"] = row
    rr = [r for r in RS if isinstance(out["cells"][f"{c}|r{r}"], dict) and "gpu_s_per_exp" in out["cells"][f"{c}|r{r}"]]
    if cost_ref in rr:
        for r in rr:
            out["cells"][f"{c}|r{r}"][f"cost_per_exp_rel_r{cost_ref}"] = round(
                out["cells"][f"{c}|r{r}"]["gpu_s_per_exp"] / out["cells"][f"{c}|r{cost_ref}"]["gpu_s_per_exp"], 3)
for arch, cs in (("R-LN-21M", CK[:2]), ("R-LN-42M", CK[2:])):
    for r in RS:
        rows = [out["cells"][f"{c}|r{r}"] for c in cs]
        if not all(isinstance(x, dict) for x in rows):
            out["pooled"][f"{arch}|r{r}"] = "incomplete"; continue
        pr = {"verified": sum(x["verified"] for x in rows)}
        if r != 3 and all("b_only_r" in x for x in rows):
            b = sum(x["b_only_r"] for x in rows); cc = sum(x["c_only_r3"] for x in rows)
            pr.update({"delta_vs_r3": b - cc, "b": b, "c": cc, "p_two_sided": round(p2(b, cc), 4)})
        out["pooled"][f"{arch}|r{r}"] = pr
print(json.dumps(out, indent=1))
