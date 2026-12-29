"""Item D measures (prereg reports/science_v2/programme_s/itemD_teacher_scaffold_prereg.md §5-6). Aggregates only.

usage: venv_s/bin/python scripts/itemD_report.py ITEMD_DIR OUT_JSON
Reads ITEMD_DIR/{sample.jsonl, gen.jsonl, grouped.jsonl, grouped_bodies.jsonl, trivial.jsonl}.
"""
import sys, os, re, json, gzip, glob, math, hashlib, collections, statistics
sys.path.insert(0, os.path.dirname(__file__))
from ps0_measure import classify_stated, norm_target, scan_depth0, dedup, STRUCT, SEQ, BYT
from itemD_verify import steps_of, is_typed_have, DECL_KW

FM = "/tmp/lvr-spongn/formalmath_v04"
HIND = "/tmp/lvr-spongn/programme_s/stage0/hindsight_candidates.jsonl.gz"
CAP = 192


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def nws(s):
    return " ".join(s.split())


def lemma_stmts(body):
    st, _ = steps_of(body)
    out = []
    for s, e in st:
        txt = "\n".join(body[s:e + 1])
        if is_typed_have(txt):
            out.append(classify_stated(txt)[1])
    return out


def conclusion(statement):
    m = DECL_KW.search(statement)
    core = statement[m.end():] if m else statement
    j, _ = scan_depth0(core, [" : ", ":\n"])
    return core[j + 1:].strip() if j >= 0 else core


def q(xs, f):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(f * (len(xs) - 1))))] if xs else None


def main():
    d, outp = sys.argv[1], sys.argv[2]
    S = [json.loads(l) for l in open(f"{d}/sample.jsonl")]
    G = {r["i"]: r for r in map(json.loads, open(f"{d}/gen.jsonl"))}
    V = {r["i"]: r for r in map(json.loads, open(f"{d}/grouped.jsonl")) if "i" in r}
    B = {r["i"]: r["body"] for r in map(json.loads, open(f"{d}/grouped_bodies.jsonl"))}
    TR = [r for r in map(json.loads, open(f"{d}/trivial.jsonl")) if "lemma" in r] if os.path.exists(f"{d}/trivial.jsonl") else []
    att = len(G)
    ver = sorted(i for i, r in V.items() if r.get("verified"))
    fails = collections.Counter(r["fail"] for r in V.values() if not r.get("verified"))
    A = {"attempted": att, "verified": len(ver), "yield": len(ver) / max(1, att), "yield_wilson95": wilson(len(ver), att),
         "failures": dict(fails), "hit_cap": sum(1 for r in G.values() if r.get("hit_cap")),
         "gen_tokens_total": sum(r.get("gen_tokens", 0) for r in G.values()),
         "gen_tokens_median": q([r.get("gen_tokens", 0) for r in G.values()], 0.5)}
    # lemmas of verified rewrites
    nl, lens, fits, distinct_goal, distinct_each, all_l = [], [], 0, 0, 0, 0
    steps_new, steps_old = [], []
    per = {}
    for i in ver:
        L = lemma_stmts(B[i]); per[i] = L
        nl.append(len(L))
        concl = nws(conclusion(S[i]["statement"]))
        seen = collections.Counter(nws(x) for x in L)
        for x in L:
            all_l += 1; lens.append(len(x)); fits += len("have h : " + x) <= CAP
            distinct_goal += nws(x) != concl
            distinct_each += seen[nws(x)] == 1
        steps_new.append(len(steps_of(B[i])[0])); steps_old.append(S[i]["top_steps"])
    A["lemmas"] = {"total": all_l, "per_rewrite_dist": dict(collections.Counter(nl)),
                   "stmt_chars_median": q(lens, 0.5), "stmt_chars_p90": q(lens, 0.9),
                   "share_fit_192_as_have": fits / max(1, all_l),
                   "share_distinct_from_conclusion": distinct_goal / max(1, all_l),
                   "share_distinct_from_each_other": distinct_each / max(1, all_l)}
    # triviality
    trv = [r for r in TR if r["i"] in set(ver)]
    nt = sum(1 for r in trv if r["trivial"])
    by_rw = collections.defaultdict(list)
    for r in trv:
        by_rw[r["i"]].append(r["trivial"])
    A["triviality"] = {"lemmas_checked": len(trv), "trivial": nt, "share_trivial": nt / max(1, len(trv)),
                       "share_nontrivial": 1 - nt / max(1, len(trv)),
                       "mean_share_trivial_per_rewrite": statistics.mean(sum(v) / len(v) for v in by_rw.values()) if by_rw else None,
                       "rewrites_all_trivial": sum(1 for v in by_rw.values() if all(v))}
    # overlap with hindsight candidates and human stated steps (same proofs)
    import pyarrow.parquet as pq
    files = {S[i]["file"] for i in ver}
    ev = collections.defaultdict(list)
    for part in sorted(glob.glob(f"{FM}/raw/part-*.parquet")):
        t = pq.read_table(part, columns=["file", "ordinal", "start", "end", "tactic", "kind", "original", "lvr_historical_split"])
        for r in t.to_pylist():
            if r["file"] in files and r["original"] and r["lvr_historical_split"] == "train":
                ev[r["file"]].append(r)
    hind = collections.defaultdict(list)
    for h in map(json.loads, gzip.open(HIND, "rt")):
        if h["file"] in files:
            hind[h["file"]].append(h)
    h_match = h_t = h_rec = h_c = s_match = s_t = s_rec = s_c = 0
    for i in ver:
        r = S[i]; f = r["file"]
        span = (tuple(r["by_start"]), tuple(r["by_end"]))
        inside = lambda e: span[0] <= (e["start"]["line"], e["start"]["column"]) and (e["end"]["line"], e["end"]["column"]) <= span[1]
        evs = [e for e in ev[f] if inside(e)]
        ords = {e["ordinal"] for e in evs}
        hn = {h["nt"] for h in hind[f] if h["ord"] in ords}
        human = set()
        for e in evs:
            if e["kind"] in STRUCT:
                continue
            cls, stmt = classify_stated(e["tactic"] or "")
            if cls and cls.startswith("stated") and stmt:
                human.add(nws(stmt))
        T = per[i]
        tn = {hashlib.sha1(norm_target(x).encode()).hexdigest()[:16] for x in T}
        h_t += len(T); h_match += sum(1 for x in T if hashlib.sha1(norm_target(x).encode()).hexdigest()[:16] in hn)
        h_c += len(hn); h_rec += len(hn & tn)
        s_t += len(T); s_match += sum(1 for x in T if nws(x) in human)
        s_c += len(human); s_rec += len(human & {nws(x) for x in T})
    A["overlap_hindsight"] = {"teacher_T_matching": h_match / max(1, h_t), "hindsight_recovered": h_rec / max(1, h_c),
                              "hindsight_candidates": h_c}
    A["overlap_human_stated"] = {"teacher_T_matching": s_match / max(1, s_t), "human_recovered": s_rec / max(1, s_c),
                                 "human_stated": s_c}
    A["proof_length"] = {"orig_top_steps_median": q(steps_old, 0.5), "rewrite_top_steps_median": q(steps_new, 0.5),
                         "mean_change": statistics.mean(a - b for a, b in zip(steps_new, steps_old)) if ver else None}
    A["gate_GD"] = {"yield_ge_30": A["yield"] >= 0.30, "nontrivial_ge_50": A["triviality"]["share_nontrivial"] >= 0.50}
    A["gate_GD"]["pass"] = A["gate_GD"]["yield_ge_30"] and A["gate_GD"]["nontrivial_ge_50"]
    json.dump(A, open(outp, "w"), indent=1)
    print(json.dumps(A, indent=1))


if __name__ == "__main__":
    main()
