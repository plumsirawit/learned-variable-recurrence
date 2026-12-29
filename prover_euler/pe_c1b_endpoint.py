"""C1b primary endpoint (prereg 13228254 §4): student r2 vs control r2 on miniF2F Valid seed 41, paired by item;
exact one-sided McNemar on pooled discordants; pass iff pooled delta > 0, p < 0.05, delta > 0 in >= 3 of 4 pairs.
Secondary: each arm vs the parent reference (b, c; two-sided exact). Aggregates only. Usage: pe_c1b_endpoint.py RESULTS"""
import glob, json, sys
from math import comb
R = sys.argv[1]
P4 = ("d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run")
def load(tag):
    rs = [json.loads(l) for f in glob.glob(f"{R}/{tag}/shard*.jsonl") for l in open(f)]
    assert len(rs) == 244 and len({r["rel"] for r in rs}) == 244, (tag, len(rs))
    return {r["rel"]: bool(r.get("verified")) for r in rs}, sum(r["errors"] > 0 for r in rs), sum(bool(r.get("solved_at") is not None) and not r.get("verified") for r in rs)
def bc(a, b): return sum(a[k] and not b[k] for k in a), sum(b[k] and not a[k] for k in a)
def p1(b, c):  # P(X >= b), X ~ Bin(b + c, 1/2)
    n = b + c; return sum(comb(n, i) for i in range(b, n + 1)) / 2 ** n if n else 1.0
def p2(b, c):
    n = b + c; k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
out = {"per_parent": {}}; B = C = pos = 0; sec = {"student_vs_parent": [0, 0], "control_vs_parent": [0, 0]}
for P in P4:
    s, se, sv = load(f"c1b_primary_r2_student_{P}"); c, ce, cv = load(f"c1b_primary_r2_control_{P}"); r, re_, rv = load(f"c1b_ref_parent_{P}")
    b, cc = bc(s, c); B += b; C += cc; d = sum(s.values()) - sum(c.values()); pos += d > 0
    bs, cs = bc(s, r); bp, cp = bc(c, r)
    sec["student_vs_parent"][0] += bs; sec["student_vs_parent"][1] += cs; sec["control_vs_parent"][0] += bp; sec["control_vs_parent"][1] += cp
    out["per_parent"][P] = {"student_r2": sum(s.values()), "control_r2": sum(c.values()), "parent": sum(r.values()), "delta": d,
                            "b_student_only": b, "c_control_only": cc, "student_vs_parent_bc": [bs, cs], "control_vs_parent_bc": [bp, cp],
                            "errors": [se, ce, re_], "vfail": [sv, cv, rv]}
pv = p1(B, C); D = B - C
out["pooled"] = {"delta": D, "b": B, "c": C, "p_one_sided": pv, "pairs_delta_pos": pos,
                 "C1b_beats_control": bool(D > 0 and pv < 0.05 and pos >= 3)}
out["secondary"] = {k: {"b": v[0], "c": v[1], "p_two_sided": p2(*v)} for k, v in sec.items()}
print(json.dumps(out, indent=1))
