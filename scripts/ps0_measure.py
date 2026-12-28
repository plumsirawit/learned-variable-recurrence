"""Programme S stage 0 (prereg reports/science_v2/programme_s/prereg.md §1): measurements on the
LVR-FormalMath v0.4 train split. CPU only. Writes aggregates to OUT/stage0_agg.json and private
per-candidate hindsight records to OUT/hindsight_candidates.jsonl.gz (never committed).

usage: python scripts/ps0_measure.py DATA_DIR OUT_DIR [--workers N]
"""
import sys, os, re, json, gzip, glob, hashlib, random, collections, statistics
from concurrent.futures import ProcessPoolExecutor

STRUCT = {"Lean.Parser.Tactic.tacticSeq", "Lean.Parser.Tactic.tacticSeq1Indented",
          "Lean.Parser.Tactic.tacticSeqBracketed", "Lean.Parser.Term.byTactic", "by", "null",
          "«;»", "«]»", "«<;>»", "Lean.cdotTk"}
SEQ = {"Lean.Parser.Tactic.tacticSeq1Indented", "Lean.Parser.Tactic.tacticSeqBracketed"}
BYT = "Lean.Parser.Term.byTactic"
CAP, WIN = 192, 1200
OPEN, CLOSE = "([{⟨⦃", ")]}⟩⦄"


def split_of(path):  # dataset card rule
    return int(hashlib.sha1(path.encode()).hexdigest(), 16) % 100


def half_of(path):  # prereg §1.2: even last hex digit = selection half
    return "sel" if int(hashlib.sha1(path.encode()).hexdigest()[-1], 16) % 2 == 0 else "eval"


def scan_depth0(s, stop_tokens):
    """Return index of first depth-0 occurrence of any stop token (checked in order of length)."""
    d, i = 0, 0
    toks = sorted(stop_tokens, key=len, reverse=True)
    while i < len(s):
        c = s[i]
        if c in OPEN: d += 1
        elif c in CLOSE: d = max(0, d - 1)
        elif d == 0:
            for t in toks:
                if s.startswith(t, i):
                    return i, t
        i += 1
    return -1, None


def classify_stated(text):
    """prereg §1.1: return (cls, statement or None). cls in stated_* / unstated_* / None."""
    t = text.lstrip()
    m = re.match(r"(haveI|have|replace|suffices|obtain|rcases|show|calc)\b", t)
    if not m:
        return None, None
    kw = m.group(1); rest = t[m.end():]
    if kw == "show":
        j, _ = scan_depth0(rest, [" from ", " by ", ":=", "\n"])
        return "stated_show", (rest[:j] if j >= 0 else rest).strip()
    if kw == "calc":
        line = rest.strip().split("\n")[0]
        j, _ = scan_depth0(line, [":="])
        return "stated_calc", (line[:j] if j >= 0 else line).strip()
    # find depth-0 ':' that is not part of ':=' before any depth-0 ':=' or '|'
    d, i, colon = 0, 0, -1
    while i < len(rest):
        c = rest[i]
        if c in OPEN: d += 1
        elif c in CLOSE: d = max(0, d - 1)
        elif d == 0:
            if rest.startswith(":=", i) or c == "|":
                break
            if c == ":" and not rest.startswith("::", i):
                colon = i; break
        i += 1
    if colon < 0:
        if kw == "suffices" and not os.environ.get("PS0_LITERAL"):  # deviation D1 (stage-0 report): `suffices T by/from` states T anonymously
            j, _ = scan_depth0(rest, [" by\n", " by ", " from ", "\n"])
            return "stated_suffices_anon", (rest[:j] if j >= 0 else rest).strip()
        return ("unstated_" + kw if kw in ("have", "haveI", "suffices", "replace", "obtain", "rcases") else None), None
    body = rest[colon + 1:]
    j, _ = scan_depth0(body, [":=", " by\n", " by ", " from ", " with "] if kw in ("suffices", "obtain", "rcases") else [":="])
    stmt = (body[:j] if j >= 0 else body).strip()
    group = {"haveI": "have", "replace": "have", "rcases": "obtain"}.get(kw, kw)
    return "stated_" + group, stmt


def norm_target(g):
    tgt = g.rsplit("⊢", 1)[-1] if "⊢" in g else g
    tgt = re.sub(r"[✝⁰¹²³⁴⁵⁶⁷⁸⁹]", "", tgt)
    return " ".join(tgt.split())


BIND_RX = [re.compile(r"^(?:intro|intros|rintro)\s+(.*)$", re.S), re.compile(r"^(?:have|haveI|obtain|rcases|cases'|set)\s+(.*?)(?::=|:|$)", re.S)]
ID_RX = re.compile(r"[A-Za-z_\u0370-\u03ff\u1f00-\u1fff][A-Za-z0-9_'\u0370-\u03ff₀-₉!?]*")
KEYWORDS = {"with", "at", "using", "only", "fun", "by", "from", "this", "_", "rfl", "h"}


def bound_names(steps_text):
    names = []
    for s in steps_text:
        t = s.lstrip()
        for rx in BIND_RX:
            m = rx.match(t)
            if m:
                frag = m.group(1)
                if t.startswith(("have", "haveI", "set")):
                    frag = frag.split()[0] if frag.split() else ""
                for n in ID_RX.findall(frag):
                    if n not in KEYWORDS and n not in names and not n[0].isupper():
                        names.append(n)
                break
    return names


def normalize_steps(texts):
    names = bound_names(texts)
    out = []
    for s in texts:
        s = " ".join(s.split())
        if names:
            mp = {n: f"_h{i+1}" for i, n in enumerate(names)}
            s = ID_RX.sub(lambda m: mp.get(m.group(0), m.group(0)), s)
        out.append(s)
    return out


def head_of(text):
    t = text.lstrip()
    if t.startswith("·") or t.startswith("."):
        return "·"
    m = ID_RX.match(t)
    return m.group(0) if m else t[:1]


def dedup(rows):
    """Deviation D2 (stage-0 report): Lean re-elaborates some source spans (the same tactic block is recorded again
    later in file order). Keep only the first event per (kind, start, end) in a file."""
    seen, out = set(), []
    for r in rows:
        k = (r["kind"], r["start"]["line"], r["start"]["column"], r["end"]["line"], r["end"]["column"])
        if k in seen:
            continue
        seen.add(k); out.append(r)
    return out, len(rows) - len(out)


def process_file(rows):
    """rows: original events of one file in ordinal order (dicts). Returns per-file aggregates."""
    file = rows[0]["file"]
    rows, ndup = dedup(rows)
    out = {"file": file, "half": half_of(file), "proofs": [], "outside_steps": 0, "order_viol": 0, "dups": ndup}
    stack = []  # (span_end, idx)
    parent = [None] * len(rows)
    span = [((r["start"]["line"], r["start"]["column"]), (r["end"]["line"], r["end"]["column"])) for r in rows]
    for i, r in enumerate(rows):
        s, e = span[i]
        while stack and not (span[stack[-1]][0] <= s and e <= span[stack[-1]][1]):
            stack.pop()
        parent[i] = stack[-1] if stack else None
        if i > 0 and span[i][0] <= span[i - 1][0] and span[i - 1][1] <= span[i][1] and span[i] != span[i - 1] and parent[i - 1] != i:
            out["order_viol"] += 1  # a later event strictly containing an earlier one: not pre-order
        stack.append(i)
    # proof unit, level for each event
    unit = [None] * len(rows); level = [0] * len(rows)
    for i, r in enumerate(rows):
        p = parent[i]
        if r["kind"] == BYT and (p is None or unit[p] is None):
            unit[i] = i; level[i] = 0
        elif p is not None and unit[p] is not None:
            unit[i] = unit[p]; level[i] = level[p] + (1 if r["kind"] in SEQ else 0)
    units = collections.OrderedDict()
    for i, r in enumerate(rows):
        if r["kind"] in STRUCT:
            continue
        p = parent[i]
        if p is None or rows[p]["kind"] not in SEQ:
            continue
        if unit[i] is None:
            out["outside_steps"] += 1; continue
        units.setdefault(unit[i], []).append(i)
    for u, steps in units.items():
        top = [i for i in steps if level[i] == 1]
        # top-level steps of the unit's own outermost sequence only (first seq child chain)
        rec = {"len": len(top), "depth": max(level[i] for i in steps), "nsteps": len(steps),
               "stated": [], "unstated": collections.Counter(), "top_text": [], "top_seq": [], "hind": []}
        for i in steps:
            txt = rows[i]["tactic"] or ""
            cls, stmt = classify_stated(txt)
            if cls is None:
                continue
            if cls.startswith("unstated"):
                rec["unstated"][cls] += 1; continue
            goals = rows[i]["goals"] or []
            g0 = goals[0] if goals else ""
            rec["stated"].append({"cls": cls, "lvl": level[i], "step_len": len(txt), "stmt_len": len(stmt),
                                  "have_len": len("have h : " + stmt),
                                  "goal_win_left": max(0, WIN - len("\n".join(goals))),
                                  "stmt_fits_win": len(stmt) <= WIN})
        rec["top_text"] = [rows[i]["tactic"] or "" for i in top]
        rec["top_seq"] = [parent[i] for i in top]
        if len(top) >= 2:
            g_first = (rows[top[0]]["goals"] or [""])
            parent_t = norm_target(g_first[0]) if g_first else ""
            for k in range(1, len(top)):
                r = rows[top[k]]
                goals = r["goals"] or []
                if not goals:
                    continue
                g0 = goals[0]
                tgt = g0.rsplit("⊢", 1)[-1].strip() if "⊢" in g0 else g0.strip()
                nt = norm_target(g0)
                rec["hind"].append({"ord": r["ordinal"], "i": k + 1, "tgt_len": len(tgt), "goal_len": len(g0),
                                    "have_fits": len("have h : " + tgt) <= CAP,
                                    "win_fits": len("\n".join(goals)) <= WIN, "ngoals": len(goals),
                                    "distinct": nt != parent_t, "nt": hashlib.sha1(nt.encode()).hexdigest()[:16]})
        out["proofs"].append(rec)
    return out


def iter_files(data_dir):
    """Yield original events grouped per train file, across part boundaries."""
    import pyarrow.parquet as pq
    cur, buf = None, []
    for part in sorted(glob.glob(os.path.join(data_dir, "raw", "part-*.parquet"))):
        t = pq.read_table(part, columns=["file", "ordinal", "goals", "tactic", "start", "end", "original", "kind", "lvr_historical_split"])
        for r in t.to_pylist():
            if r["file"] != cur:
                if buf: yield buf
                cur, buf = r["file"], []
            if r["lvr_historical_split"] != "train" or not r["original"]:
                continue
            buf.append(r)
    if buf: yield buf


def ngram_counts(seqs, n):
    c = collections.Counter(); proofs = collections.defaultdict(set); files = collections.defaultdict(set)
    for pid, f, s in seqs:
        for j in range(len(s) - n + 1):
            g = tuple(s[j:j + n]); c[g] += 1; proofs[g].add(pid); files[g].add(f)
    return c, proofs, files


def build_library(seqs, M):
    """Greedy saved-steps selection on the selection half (prereg §1.2)."""
    seqs = [list(s) for _, _, s in seqs]
    lib = []; nxt = 0
    for _ in range(M):
        best, bs = None, 0
        cnt = collections.Counter()
        for s in seqs:
            for n in (2, 3, 4):
                last = {}
                for j in range(len(s) - n + 1):
                    g = tuple(s[j:j + n])
                    if any(isinstance(x, int) for x in g):
                        continue
                    if last.get(g, -10) > j - n:  # overlap
                        continue
                    last[g] = j; cnt[g] += 1
        for g, k in cnt.items():
            sv = (len(g) - 1) * k
            if sv > bs or (sv == bs and best is not None and g < best):
                best, bs = g, sv
        if best is None or bs <= 0:
            break
        lib.append((best, bs)); tok = nxt; nxt += 1
        n = len(best)
        for s in seqs:
            j = 0
            while j <= len(s) - n:
                if tuple(s[j:j + n]) == best:
                    s[j:j + n] = [tok]
                j += 1
    return lib


def apply_library(seqs, lib):
    pats = sorted({g for g, _ in lib}, key=len, reverse=True)
    byn = collections.defaultdict(set)
    for g in pats: byn[len(g)].add(g)
    shortened, saved = 0, []
    for _, _, s in seqs:
        j, sv = 0, 0
        while j < len(s):
            hit = False
            for n in (4, 3, 2):
                if j + n <= len(s) and tuple(s[j:j + n]) in byn[n]:
                    sv += n - 1; j += n; hit = True; break
            if not hit: j += 1
        if sv:
            shortened += 1; saved.append(sv)
    return shortened, saved


def main():
    data_dir, out_dir = sys.argv[1], sys.argv[2]
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 8
    os.makedirs(out_dir, exist_ok=True)
    A = collections.Counter(); stated_cls = collections.Counter(); unstated = collections.Counter()
    cap = collections.Counter(); lens = collections.defaultdict(list); depth_hist = collections.Counter()
    len_hist = collections.Counter(); hind = collections.Counter(); hind_tgtlen = []; nt_proofs = collections.defaultdict(set)
    seq_text = {"sel": [], "eval": []}; seq_head = {"sel": [], "eval": []}
    proof_has_stated_cap = 0; multi = 0; pid = 0; files = 0; order_viol = 0; outside = 0
    hgz = gzip.open(os.path.join(out_dir, "hindsight_candidates.jsonl.gz"), "wt")
    with ProcessPoolExecutor(workers) as ex:
        for res in ex.map(process_file, iter_files(data_dir), chunksize=8):
            files += 1; order_viol += res["order_viol"]; outside += res["outside_steps"]; A["dup_events_dropped"] += res["dups"]
            for p in res["proofs"]:
                pid += 1; A["proofs"] += 1; A["steps"] += p["nsteps"]; A["top_steps"] += p["len"]
                len_hist[min(p["len"], 20)] += 1; depth_hist[min(p["depth"], 10)] += 1
                is_multi = p["len"] >= 2; multi += is_multi
                unstated.update(p["unstated"])
                surv = False
                for s in p["stated"]:
                    stated_cls[s["cls"]] += 1
                    a = s["step_len"] > CAP; b = a and s["have_len"] <= CAP; c = s["stmt_len"] > CAP
                    cap["a_step_over"] += a; cap["b_have_fits_step_over"] += b; cap["c_stmt_over"] += c
                    cap["stated_total"] += 1; cap["survive"] += (not a)
                    lens["stmt_len"].append(s["stmt_len"]); lens["step_len"].append(s["step_len"])
                    cap["stmt_fits_win"] += s["stmt_fits_win"]
                    if not a: surv = True
                if p["stated"]: A["proofs_with_stated"] += 1
                if is_multi and p["stated"]: A["multi_with_stated"] += 1
                if is_multi and surv: proof_has_stated_cap += 1
                if is_multi:
                    # same-sequence contiguous top-level steps
                    norm = normalize_steps(p["top_text"])
                    heads = [head_of(t) for t in p["top_text"]]
                    runs, cur, cs = [], [], None
                    for t, h, sq in zip(norm, heads, p["top_seq"]):
                        if sq != cs and cur: runs.append(cur); cur = []
                        cs = sq; cur.append((t, h))
                    if cur: runs.append(cur)
                    for r in runs:
                        seq_text[res["half"]].append((pid, res["file"], [t for t, _ in r]))
                        seq_head[res["half"]].append((pid, res["file"], [h for _, h in r]))
                for h in p["hind"]:
                    hind["cand"] += 1; hind["distinct"] += h["distinct"]; hind["have_fits"] += h["have_fits"]
                    hind["win_fits"] += h["win_fits"]; hind["multigoal"] += h["ngoals"] > 1
                    hind["distinct_fit"] += h["distinct"] and h["have_fits"]
                    hind_tgtlen.append(h["tgt_len"]); nt_proofs[h["nt"]].add(pid)
                    hgz.write(json.dumps({"file": res["file"], "ord": h["ord"], "i": h["i"], "distinct": h["distinct"],
                                          "have_fits": h["have_fits"], "nt": h["nt"], "pid": pid}) + "\n")
    hgz.close()
    dup_cands = sum(len(v) for v in nt_proofs.values() if len(v) > 1)
    def q(xs, p):
        xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None
    agg = {"files": files, "order_violations": order_viol, "outside_unit_steps": outside, **A,
           "multi_step_proofs": multi, "len_hist_cap20": dict(sorted(len_hist.items())),
           "depth_hist_cap10": dict(sorted(depth_hist.items())),
           "stated_by_class": dict(stated_cls), "unstated_by_kw": dict(unstated), "cap": dict(cap),
           "stmt_len_q": {p: q(lens["stmt_len"], p) for p in (.5, .9, .99)},
           "step_len_q": {p: q(lens["step_len"], p) for p in (.5, .9, .99)},
           "multi_with_cap_surviving_stated": proof_has_stated_cap,
           "hindsight": {**hind, "distinct_normalized_targets": len(nt_proofs), "candidates_dup_across_proofs": dup_cands,
                         "tgt_len_q": {p: q(hind_tgtlen, p) for p in (.5, .9, .99)}}}
    # n-grams over all multi-step sequences
    allt = seq_text["sel"] + seq_text["eval"]; allh = seq_head["sel"] + seq_head["eval"]
    ng = {}
    for name, seqs in (("text", allt), ("head", allh)):
        ng[name] = {}
        common_proofs = set()
        for n in (2, 3, 4):
            c, pr, fi = ngram_counts(seqs, n)
            top = sorted(c.items(), key=lambda kv: (-len(pr[kv[0]]), -kv[1], kv[0]))[:50]
            ng[name][n] = [{"gram": list(g), "count": k, "proofs": len(pr[g]), "files": len(fi[g])} for g, k in top]
            for g, ps in pr.items():
                if len(ps) >= 20: common_proofs |= ps
        ng[name]["share_multi_with_ngram_ge20proofs"] = len(common_proofs) / max(1, multi)
    agg["ngrams"] = ng
    mac = {}
    eval_multi = len({p for p, _, _ in seq_text["eval"]})
    for name, seqs in (("text", seq_text), ("head", seq_head)):
        mac[name] = {}
        lib = build_library(seqs["sel"], 256)
        for M in (16, 64, 256):
            sh, sv = apply_library(seqs["eval"], lib[:M])
            # proof-level: aggregate saved by pid
            mac[name][M] = {"lib_size": len(lib[:M]), "eval_multi_proofs": eval_multi,
                            "seq_shortened": sh, "saved_total": sum(sv),
                            "saved_mean": (sum(sv) / len(sv)) if sv else 0, "saved_median": statistics.median(sv) if sv else 0}
        # proofs shortened (pid-level) for each M
        for M in (16, 64, 256):
            pats = {g for g, _ in lib[:M]}
            pids = set()
            for p_, _, s in seqs["eval"]:
                for n in (2, 3, 4):
                    if any(tuple(s[j:j + n]) in pats for j in range(len(s) - n + 1)):
                        pids.add(p_); break
            mac[name][M]["proofs_shortened"] = len(pids)
            mac[name][M]["share_eval_multi_shortened"] = len(pids) / max(1, eval_multi)
        mac[name]["top_macros"] = [{"gram": list(g), "saved_sel": s} for g, s in lib[:16]]
    agg["macros"] = mac
    json.dump(agg, open(os.path.join(out_dir, "stage0_agg.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: agg[k] for k in ("files", "proofs", "multi_step_proofs", "order_violations")}))


if __name__ == "__main__":
    main()
