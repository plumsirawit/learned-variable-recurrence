"""Programme S stage 0, prereg §1.3 Lean check: on a fixed random sample of 500 hindsight candidates (distinct from
their parent goal), reach the state before top-level step i by elaborating the human proof's first i-1 top-level
steps (file prefix env + the declaration with steps i..end of that sequence replaced by `sorry`), then try each
single automation tactic, 10 s each, on the first goal (`focus` + `done`). CPU only.

usage: CUDA_VISIBLE_DEVICES= python scripts/ps0_lean_check.py STAGE0_DIR DATA_DIR [--workers 8] [--n 500]
Writes STAGE0_DIR/lean_check.jsonl (private, per item) and STAGE0_DIR/lean_check_agg.json (aggregates).
"""
import sys, os, json, gzip, random, collections, math, time, hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
MATHLIB = Path("/tmp/lvr-spongn/lean/prover/.lake/packages/mathlib")
TACS = ["rfl", "simp", "omega", "norm_num", "linarith", "decide", "aesop"]
SEED, N = 20261230, 500
BYT = "Lean.Parser.Term.byTactic"
SEQ = {"Lean.Parser.Tactic.tacticSeq1Indented", "Lean.Parser.Tactic.tacticSeqBracketed"}


def sample(stage0_dir, n):
    keys = []
    with gzip.open(os.path.join(stage0_dir, "hindsight_candidates.jsonl.gz"), "rt") as f:
        for line in f:
            r = json.loads(line)
            if r["distinct"]:
                keys.append((r["file"], r["ord"], r["i"], r["have_fits"]))
    keys.sort()
    return random.Random(SEED).sample(keys, n), len(keys)


def file_events(data_dir, files):
    import pyarrow.parquet as pq, pyarrow.dataset as ds, glob
    d = ds.dataset(sorted(glob.glob(os.path.join(data_dir, "raw", "part-*.parquet"))), format="parquet")
    t = d.to_table(filter=ds.field("file").isin(sorted(files)) & (ds.field("original") == True),
                   columns=["file", "ordinal", "goals", "tactic", "start", "end", "kind"])
    by = collections.defaultdict(list)
    for r in t.to_pylist():
        by[r["file"]].append(r)
    for v in by.values():
        v.sort(key=lambda r: r["ordinal"])
    return by


def locate(rows, ordinal):
    """Return (step_row, seq_row, unit_row) using the same pre-order containment as ps0_measure."""
    import ps0_measure as PM
    rows, _ = PM.dedup(rows)
    span = [((r["start"]["line"], r["start"]["column"]), (r["end"]["line"], r["end"]["column"])) for r in rows]
    stack, parent = [], [None] * len(rows)
    for i in range(len(rows)):
        s, e = span[i]
        while stack and not (span[stack[-1]][0] <= s and e <= span[stack[-1]][1]):
            stack.pop()
        parent[i] = stack[-1] if stack else None
        stack.append(i)
    idx = next(i for i, r in enumerate(rows) if r["ordinal"] == ordinal)
    seq = parent[idx]
    u = seq
    unit = None
    while u is not None:
        if rows[u]["kind"] == BYT:
            unit = u
        u = parent[u]
    return rows[idx], rows[seq], rows[unit]


def offset(lines, line, col):
    return sum(len(l) + 1 for l in lines[:line - 1]) + col


def norm(g):
    import re
    return " ".join(re.sub(r"[✝⁰¹²³⁴⁵⁶⁷⁸⁹]", "", g).split())


def check_one(job):
    from lvr.lean_repl import Repl
    # 28 Dec 22:40 OOM fix: every `{"cmd": prefix}` re-imports Mathlib into a new environment that the REPL keeps,
    # so a reused REPL grew to ~85 GB. Use a fresh, import-free REPL per sample and close it afterwards.
    R = Repl(imports="#eval 0", timeout=10.0)
    try:
        return _check(R, job)
    finally:
        R.close()


def _check(R, job):
    key, step, seq, unit = job
    rec = {"file": key[0], "ord": key[1], "i": key[2], "have_fits": key[3]}
    t0 = time.time()
    src = (MATHLIB / key[0]).read_text()
    lines = src.split("\n")
    sl, sc = step["start"]["line"], step["start"]["column"]
    if not lines[sl - 1][sc:].startswith((step["tactic"] or "")[:20]):
        rec["status"] = "unreachable:position"; return rec
    ul = unit["start"]["line"]
    # declaration start: last blank line before the proof unit (Mathlib style separates declarations by blank lines)
    cut = ul - 1
    while cut > 0 and lines[cut - 1].strip() != "":
        cut -= 1
    el = seq["end"]["line"]
    stop = el
    while stop < len(lines) and lines[stop].strip() != "":
        stop += 1
    a = offset(lines, sl, sc); b = offset(lines, el, seq["end"]["column"])
    decl = src[offset(lines, cut + 1, 0):a] + "sorry" + src[b:offset(lines, stop + 1, 0) if stop < len(lines) else len(src)]
    prefix = "\n".join(lines[:cut])
    r = R._send({"cmd": prefix}, timeout=900)
    if "env" not in r:
        rec["status"] = "unreachable:prefix"; rec["s"] = round(time.time() - t0, 1); return rec
    r2 = R._send({"cmd": decl, "env": r["env"]}, timeout=600)
    sor = r2.get("sorries") or []
    errs = [m for m in r2.get("messages", []) if m.get("severity") == "error"]
    if not sor:
        rec["status"] = "unreachable:nosorry"; rec["s"] = round(time.time() - t0, 1); return rec
    rec["decl_errors"] = len(errs)
    want = (sl - cut, sc)
    pick = [s for s in sor if (s["pos"]["line"], s["pos"]["column"]) == want] or sor[:1]
    ps = pick[0]["proofState"]
    rec["state_match"] = norm(pick[0]["goal"].split("\n\ncase")[0]).startswith(norm((step["goals"] or [""])[0])[:200])
    res = {}
    for tac in TACS:
        out = R.tactic(ps, "focus\n  " + tac + "\n  done")
        res[tac] = ("error" not in out)
    rec["closed"] = res; rec["any"] = any(res.values()); rec["status"] = "ok"
    rec["s"] = round(time.time() - t0, 1)
    return rec


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def main():
    stage0, data = sys.argv[1], sys.argv[2]
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 8
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else N
    samp, npop = sample(stage0, N)
    samp = samp[:n]
    ev = file_events(data, {k[0] for k in samp})
    jobs = []
    for k in samp:
        st, sq, un = locate(ev[k[0]], k[1])
        jobs.append((k, st, sq, un))
    path = os.path.join(stage0, "lean_check.jsonl")
    recs = [json.loads(l) for l in open(path)] if os.path.exists(path) else []   # resume: keep finished samples
    done = {(r["file"], r["ord"]) for r in recs}
    jobs = [j for j in jobs if (j[0][0], j[0][1]) not in done]
    print(f"resume: {len(recs)} done, {len(jobs)} to run", flush=True)
    out = open(path, "a")
    with ProcessPoolExecutor(workers) as ex:
        for rec in ex.map(check_one, jobs):
            recs.append(rec); out.write(json.dumps(rec) + "\n"); out.flush()
    ok = [r for r in recs if r["status"] == "ok"]
    k_any = sum(r["any"] for r in ok)
    agg = {"population_distinct": npop, "sampled": len(recs), "reached": len(ok),
           "unreachable": dict(collections.Counter(r["status"] for r in recs if r["status"] != "ok")),
           "state_match": sum(bool(r.get("state_match")) for r in ok), "decl_errors_nonzero": sum(r.get("decl_errors", 0) > 0 for r in ok),
           "closed_any": k_any, "closed_any_share": round(k_any / max(1, len(ok)), 4), "closed_any_wilson95": wilson(k_any, len(ok)),
           "closed_by_tactic": {t: sum(r["closed"][t] for r in ok) for t in TACS},
           "have_fits_reached": sum(r["have_fits"] for r in ok),
           "have_fits_not_closed": sum(r["have_fits"] and not r["any"] for r in ok),
           "seconds_total": round(sum(r.get("s", 0) for r in recs), 1)}
    agg["have_fits_not_closed_wilson95"] = wilson(agg["have_fits_not_closed"], len(ok))
    json.dump(agg, open(os.path.join(stage0, "lean_check_agg.json"), "w"), indent=1)
    print(json.dumps(agg))


if __name__ == "__main__":
    main()
