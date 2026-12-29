"""Pilots V/N analysis (aggregates only): paired verified solves of each arm vs BASE, pooled over parents.
Exact two-sided McNemar on the discordant pairs, Holm over the arms given. CI: the exact Clopper-Pearson 95%
interval for q = b / (b + c), mapped to the paired difference Delta = (2q - 1)(b + c), in targets (conditional on
b + c). Usage: rp_mcnemar.py BASE.jsonl[,..] ARM=FILE[,..] [ARM=FILE ...]   (keys: checkpoint, rel, decl)"""
import json, sys
from math import comb


def load(spec):
    out = {}
    for fn in spec.split(","):
        for l in open(fn):
            r = json.loads(l); out[(r.get("checkpoint"), r["rel"], r["decl"])] = bool(r.get("verified"))
    return out


def p_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def cp(x, n, a=0.05):
    if n == 0:
        return (0.0, 1.0)
    def tail_ge(p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x, n + 1))

    def tail_le(p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, x + 1))
    lo, hi = 0.0, 1.0
    if x > 0:
        l, h = 0.0, 1.0
        for _ in range(60):
            m = (l + h) / 2; (l, h) = (m, h) if tail_ge(m) < a / 2 else (l, m)
        lo = l
    if x < n:
        l, h = 0.0, 1.0
        for _ in range(60):
            m = (l + h) / 2; (l, h) = (l, m) if tail_le(m) < a / 2 else (m, h)
        hi = h
    return lo, hi


base = load(sys.argv[1]); rows = []
for spec in sys.argv[2:]:
    name, fns = spec.split("=", 1); arm = load(fns)
    keys = sorted(set(base) & set(arm))
    b = sum(arm[k] and not base[k] for k in keys); c = sum(base[k] and not arm[k] for k in keys)
    per = {}
    for k in keys:
        per.setdefault(str(k[0]), [0, 0]); per[str(k[0])][0] += arm[k]; per[str(k[0])][1] += base[k]
    lo, hi = cp(b, b + c)
    rows.append({"arm": name, "pairs": len(keys), "arm_verified": sum(arm[k] for k in keys),
                 "base_verified": sum(base[k] for k in keys), "b_arm_only": b, "c_base_only": c,
                 "delta": b - c, "p_exact_two_sided": p_exact(b, c), "per_parent_arm_base": per,
                 "ci95_delta_pairs": [round((2 * lo - 1) * (b + c), 2), round((2 * hi - 1) * (b + c), 2)]})
order = sorted(range(len(rows)), key=lambda i: rows[i]["p_exact_two_sided"]); m = len(rows); run = 0.0
for r_i, i in enumerate(order):
    run = max(run, min(1.0, (m - r_i) * rows[i]["p_exact_two_sided"])); rows[i]["p_holm"] = run
print(json.dumps(rows, indent=1))
