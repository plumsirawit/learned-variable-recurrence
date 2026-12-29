"""C1 diagnosis set builder (Science spec 89d713a7; seed 20261229; private outputs, mode 600).
--ref    D2-ref : 20,000 v0.3.2 pair occurrences from the historical train partition, drawn uniformly without
                  replacement over occurrences sorted by (file, ordinal).
--d3train D3-train: 2,000 goal states from the train partition, at most one per declaration. The pairs view has no
                  declaration field, so at most one state per FILE is used (stricter): 2,000 train files drawn in
                  sorted order, then one occurrence per drawn file (same RNG stream).
--slice  D2 slice: traced post-pin pairs (d2_trace.py --sel output) minus every pair whose identity
                  sha256(json.dumps([goals, tactic])) equals a v0.3.2 training identity; if > 20,000 remain, 20,000
                  drawn after sorting by (file, decl_line, ordinal). D3-post: 2,000 states from the slice, one per
                  declaration (2,000 declarations drawn in sorted order, then one pair each).
Record: {"g": goals, "t": tactic, "cl": cluster id (declaration for the slice; file for D2-ref / D3-train)}.
Usage: d2_sets.py INDEX.gz ROWS.jsonl OUTDIR [--ref] [--d3train] [--slice TRACE.jsonl SELECTED.json]"""
import gzip, hashlib, json, os, random, sys, collections
SEED = 20261229
idx_p, rows_p, out = sys.argv[1:4]; args = sys.argv[4:]
C = {}

def dump(name, recs):
    p = os.path.join(out, name)
    with open(p, "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.chmod(p, 0o600)

need_rows = "--ref" in args or "--d3train" in args
train_ids = set(); occ = []
with gzip.open(idx_p, "rt") as ix, open(rows_p, encoding="utf-8") as rows:
    for il, rl in zip(ix, rows):
        i = json.loads(il); train_ids.add(i["id"])
        if need_rows and i["s"] == "train":
            j = json.loads(rl); occ.append((i["f"], i["o"], j["g"], j["t"]))
occ.sort(key=lambda x: (x[0], x[1]))
if "--ref" in args:
    pick = random.Random(SEED).sample(range(len(occ)), 20000)
    dump("d2_ref.jsonl", [{"g": occ[k][2], "t": occ[k][3], "cl": occ[k][0]} for k in pick])
    C["d2_ref_pool"] = len(occ); C["d2_ref"] = 20000
if "--d3train" in args:
    by = collections.defaultdict(list)
    for o in occ:
        by[o[0]].append(o)
    rng = random.Random(SEED); fl = rng.sample(sorted(by), 2000)
    dump("d3_train.jsonl", [{"g": (o := rng.choice(by[f]))[2], "t": o[3], "cl": f} for f in fl])
    C["d3_train_files_pool"] = len(by); C["d3_train"] = 2000
if "--slice" in args:
    k = args.index("--slice"); trace_p, sel_p = args[k + 1], args[k + 2]
    dl = {(d["file"], d["name"]): d["l"] for d in json.load(open(sel_p))["decls"]}
    pool = []; dropped = 0; files = set(); st = collections.Counter()
    for l in open(trace_p, encoding="utf-8"):
        r = json.loads(l); st[r["status"]] += 1
        for p in r["pairs"]:
            ident = hashlib.sha256(json.dumps([p["goals"], p["tactic"]], ensure_ascii=False,
                                              separators=(",", ":")).encode()).hexdigest()
            if ident in train_ids:
                dropped += 1; continue
            pool.append((r["file"], dl[(r["file"], p["decl"])], p["ord"], p["goals"], p["tactic"], p["decl"]))
    pool.sort(key=lambda x: (x[0], x[1], x[2]))
    sample = random.Random(SEED).sample(pool, 20000) if len(pool) > 20000 else pool
    sample.sort(key=lambda x: (x[0], x[1], x[2]))
    dump("d2_slice.jsonl", [{"g": s[3], "t": s[4], "cl": s[0] + "::" + s[5]} for s in sample])
    by = collections.defaultdict(list)
    for s in sample:
        by[s[0] + "::" + s[5]].append(s)
    rng = random.Random(SEED); dk = rng.sample(sorted(by), min(2000, len(by)))
    dump("d3_post.jsonl", [{"g": (s := rng.choice(by[d]))[3], "t": s[4], "cl": d} for d in dk])
    C.update(trace_files=dict(st), slice_pairs_traced=len(pool) + dropped, slice_dropped_identical_to_training=dropped,
             slice_pool=len(pool), slice_pairs=len(sample), slice_decls=len(by),
             slice_files=len({s[0] for s in sample}), d3_post=len(dk))
print(json.dumps(C))
