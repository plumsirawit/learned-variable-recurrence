"""Rendering parity (director-approved, before any D2 score): compare pairs traced at the pin with the v0.3.2 rows
of the same files, by (file, ordinal): goals list and tactic must be identical. Aggregates on stdout.
Usage: d2_parity.py INDEX.jsonl.gz ROWS.jsonl TRACE.jsonl [TRACE2.jsonl ...]"""
import gzip, json, sys
idx_p, rows_p, traces = sys.argv[1], sys.argv[2], sys.argv[3:]
want = {}
tr = [[json.loads(l) for l in open(t, encoding="utf-8")] for t in traces]
files = {r["file"] for t in tr for r in t}
with gzip.open(idx_p, "rt") as idx, open(rows_p, encoding="utf-8") as rows:
    for il, rl in zip(idx, rows):
        i = json.loads(il)
        if i["f"] in files:
            j = json.loads(rl); want[(i["f"], i["o"])] = (j["g"], j["t"])
for t, recs in zip(traces, tr):
    for r in recs:
        got = {(r["file"], p["ord"]): (p["goals"], p["tactic"]) for p in r["pairs"]}
        ref = {k: v for k, v in want.items() if k[0] == r["file"]}
        both = set(got) & set(ref)
        eq = sum(got[k] == ref[k] for k in both); geq = sum(got[k][0] == ref[k][0] for k in both)
        teq = sum(got[k][1] == ref[k][1] for k in both)
        ex = next((k for k in sorted(both) if got[k] != ref[k]), None)
        diff = None
        if ex:
            a, b = "\n".join(got[ex][0]), "\n".join(ref[ex][0])
            i = next((n for n in range(min(len(a), len(b))) if a[n] != b[n]), min(len(a), len(b)))
            diff = {"ord": ex[1], "at": i, "traced": a[max(0, i - 40):i + 40], "train": b[max(0, i - 40):i + 40],
                    "tactic_equal": got[ex][1] == ref[ex][1]}
        print(json.dumps({"trace": t.rsplit("/", 1)[-1], "status": r["status"], "dataset_pairs": len(ref),
                          "traced_pairs": len(got), "matched_ordinals": len(both), "identical": eq,
                          "goals_identical": geq, "tactic_identical": teq, "first_diff": diff}, ensure_ascii=False))
