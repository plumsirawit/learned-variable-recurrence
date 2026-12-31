"""Aggregate check: do dev-panel theorems' files/lines occur in the v0.6 Mathlib historical splits? Private; counts only."""
import collections, json, sys
import pyarrow.parquet as pq
root, tgt = sys.argv[1:3]
T = [json.loads(l) for l in open(tgt)]
dev = collections.defaultdict(list)
for r in T: dev[r["file"]].append(r["decl_line"])
for sp in ("train", "validation", "test"):
    t = pq.read_table(f"{root}/data/mathlib/freeze-01/{sp}.parquet", columns=["file", "start_line", "family", "decl" if False else "file"]).to_pydict()
    files = set(t["file"]); hit = [f for f in dev if f in files]
    # rows in a dev file whose start_line lies within 400 lines after a dev decl_line and before the next dev decl or EOF
    near = 0
    for f, l in zip(t["file"], t["start_line"]):
        if f in dev and any(0 <= l - d < 60 for d in dev[f]): near += 1
    print(f"SPLIT {sp}: rows {len(t['file'])} files {len(files)} | dev files present {len(hit)}/{len(dev)} | rows within 60 lines after a dev decl {near}")
fam = pq.read_table(f"{root}/data/mathlib/freeze-01/train.parquet", columns=["family", "file"]).to_pydict()
c = collections.Counter(fam["family"]); print("FAMILY distinct", len(c), "top sizes", sorted(c.values())[-5:], "files", len(set(fam["file"])))
print("FAMILY example values (hash only)", [hash(x) % 1000 for x in list(c)[:3]])
