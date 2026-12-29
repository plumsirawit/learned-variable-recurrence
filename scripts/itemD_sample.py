"""Item D (prereg reports/science_v2/programme_s/itemD_teacher_scaffold_prereg.md §2): draw the 2,000-theorem
teacher-rewrite sample from the training split. CPU only; reads no benchmark material and no outcomes.

Eligible theorem: in mathlib_ds/train_theorems.jsonl (harness-eligible prefix state), not a dev/test file, not in the
C1 pool or the B2 p2_pool / p2_dev800, whose declaration value is a direct `:= by` tactic block (the outermost
`by` unit of stage 0) with >= 3 top-level steps (stage-0 definition) and by-block source text <= 1,500 characters.
Files are drawn in seeded order (seed 20261230); up to 8 eligible theorems per file in source order; stop at 2,000.

usage: venv_s/bin/python scripts/itemD_sample.py OUT_DIR
Writes OUT_DIR/sample.jsonl (private: statement, proof text, spans) and prints aggregates.
"""
import sys, os, re, json, glob, hashlib, random, collections
sys.path.insert(0, os.path.dirname(__file__))
from ps0_measure import dedup, STRUCT, SEQ, BYT, scan_depth0  # stage-0 definitions, unchanged

DS = "/tmp/lvr-spongn/mathlib_ds"
FM = "/tmp/lvr-spongn/formalmath_v04"
MATHLIB = "/tmp/lvr-spongn/lean/prover/.lake/packages/mathlib"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED, PER_FILE, N, MAXCH, MINSTEPS = 20261230, 8, 2000, 1500, 3


def units_of(rows):
    """Stage-0 proof units: outermost `by` events -> (by span, top-level step count)."""
    rows, _ = dedup(rows)
    span = [((r["start"]["line"], r["start"]["column"]), (r["end"]["line"], r["end"]["column"])) for r in rows]
    stack, parent = [], [None] * len(rows)
    for i in range(len(rows)):
        s, e = span[i]
        while stack and not (span[stack[-1]][0] <= s and e <= span[stack[-1]][1]):
            stack.pop()
        parent[i] = stack[-1] if stack else None
        stack.append(i)
    unit, level = [None] * len(rows), [0] * len(rows)
    for i, r in enumerate(rows):
        p = parent[i]
        if r["kind"] == BYT and (p is None or unit[p] is None):
            unit[i] = i
        elif p is not None and unit[p] is not None:
            unit[i] = unit[p]; level[i] = level[p] + (1 if r["kind"] in SEQ else 0)
    top = collections.Counter()
    for i, r in enumerate(rows):
        if r["kind"] in STRUCT or parent[i] is None or rows[parent[i]]["kind"] not in SEQ or unit[i] is None:
            continue
        if level[i] == 1:
            top[unit[i]] += 1
    return [(span[u], top[u]) for u in sorted(set(x for x in unit if x is not None)) if unit[u] == u]


def offset(lines_cum, line, col):
    return lines_cum[line - 1] + col


def main():
    out = sys.argv[1]
    thms = [json.loads(l) for l in open(f"{DS}/train_theorems.jsonl")]
    excl = set()
    for t in map(json.loads, open(f"{REPO}/reports/science_v2/programme_c/c1_target_pool.jsonl")):
        excl.add((t["file"], t["decl_line"]))
    for fn in ("p2_pool.jsonl", "p2_dev800.jsonl"):
        for t in map(json.loads, open(f"{DS}/{fn}")):
            excl.add((t["file"], t["decl_line"]))
    bad_files = {json.loads(l)["file"] for fn in ("dev_theorems.jsonl", "test_theorems.jsonl") for l in open(f"{DS}/{fn}")}
    by_file = collections.defaultdict(list)
    for t in thms:
        if t["file"] not in bad_files and (t["file"], t["decl_line"]) not in excl:
            by_file[t["file"]].append(t)
    files = sorted(by_file)
    random.Random(SEED).shuffle(files)
    need = set(files)

    import pyarrow.parquet as pq
    events = collections.defaultdict(list)
    for part in sorted(glob.glob(f"{FM}/raw/part-*.parquet")):
        t = pq.read_table(part, columns=["file", "ordinal", "start", "end", "original", "kind", "lvr_historical_split"])
        for r in t.to_pylist():
            if r["file"] in need and r["original"] and r["lvr_historical_split"] == "train":
                events[r["file"]].append(r)

    A = collections.Counter(); sample = []; nfiles = 0
    for f in files:
        if len(sample) >= N:
            break
        if f not in events:
            A["file_no_events"] += 1; continue
        src = open(f"{MATHLIB}/{f}", encoding="utf-8").read()
        lines = src.split("\n"); cum = [0]
        for ln in lines:
            cum.append(cum[-1] + len(ln) + 1)
        units = units_of(sorted(events[f], key=lambda r: r["ordinal"]))
        decls = sorted(by_file[f], key=lambda t: t["decl_line"])
        dlines = sorted({t["decl_line"] for t in thms if t["file"] == f})
        taken = 0
        for t in decls:
            if taken >= PER_FILE or len(sample) >= N:
                break
            A["candidates"] += 1
            nxt = min([d for d in dlines if d > t["decl_line"]] or [len(lines) + 1])
            us = [u for u in units if t["decl_line"] <= u[0][0][0] < nxt]
            if not us:
                A["x_no_by_unit"] += 1; continue
            (s, e), nsteps = us[0]
            a, b = offset(cum, *s), offset(cum, *e)
            header = src[cum[t["decl_line"] - 1]:a]
            hs = header.rstrip()
            j, _ = scan_depth0(hs, [":="])
            if not hs.endswith(":=") or j != len(hs) - 2 or src[a:a + 2] != "by":
                A["x_not_direct_by"] += 1; continue
            proof = src[a:b]
            if nsteps < MINSTEPS:
                A["x_lt3_steps"] += 1; continue
            if len(proof) > MAXCH:
                A["x_gt1500"] += 1; continue
            if b < len(src) and src[b:b + 1] not in ("", "\n", " "):
                A["x_span_tail"] += 1; continue
            sample.append({"file": f, "decl": t["decl"], "decl_line": t["decl_line"], "statement": hs[:-2].rstrip(),
                           "proof": proof, "by_start": list(s), "by_end": list(e), "top_steps": nsteps})
            taken += 1
        if taken:
            nfiles += 1
    os.makedirs(out, exist_ok=True)
    with open(f"{out}/sample.jsonl", "w") as fo:
        for r in sample:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    keys = "\n".join(f"{r['file']}\t{r['decl_line']}" for r in sample) + "\n"
    agg = {"n": len(sample), "files": nfiles, "files_scanned": files.index(sample[-1]["file"]) + 1 if sample else 0,
           "keys_sha256": hashlib.sha256(keys.encode()).hexdigest(),
           "sample_sha256": hashlib.sha256(open(f"{out}/sample.jsonl", "rb").read()).hexdigest(),
           "top_steps_median": sorted(r["top_steps"] for r in sample)[len(sample) // 2] if sample else None,
           "proof_chars_median": sorted(len(r["proof"]) for r in sample)[len(sample) // 2] if sample else None,
           "excluded_names": len(excl), "excluded_files": len(bad_files), **A}
    json.dump(agg, open(f"{out}/sample_agg.json", "w"), indent=1)
    print(json.dumps(agg))


if __name__ == "__main__":
    main()
