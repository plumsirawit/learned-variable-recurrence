"""C1b preparation (frozen prereg 13228254 §2, §6 step 2-3; private outputs, aggregates on stdout).
1. C1b-val / C1b-report: the 160 post-pin slice files sorted bytewise, random.Random(20261230).shuffle, first 80 = val.
   Pairs of the D2 slice set (9,047; field cl = 'file::decl') go to val.jsonl / report.jsonl.
2. C1b pool: all 512 ranks of c1_target_pool.jsonl (sha checked by the caller) minus the C1 Amendment-2 ineligible
   ones (eligibility_status.json); slot = position among the eligible in rank order.
Usage: pe_c1b_prep.py SLICE.jsonl PROPOSAL.jsonl ELIG.json OUTDIR"""
import collections, json, os, random, sys
slice_p, prop_p, elig_p, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
recs = [json.loads(l) for l in open(slice_p, encoding="utf-8")]
files = sorted({r["cl"].split("::")[0] for r in recs}, key=lambda s: s.encode())
assert len(files) == 160, len(files)
random.Random(20261230).shuffle(files)
val = set(files[:80])
C = {}
for name, keep in (("val", True), ("report", False)):
    sub = [r for r in recs if (r["cl"].split("::")[0] in val) == keep]
    with open(os.path.join(out, f"{name}.jsonl"), "w", encoding="utf-8") as f:
        for r in sub:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.chmod(os.path.join(out, f"{name}.jsonl"), 0o600)
    C[name] = {"files": 80, "pairs": len(sub), "decls": len({r["cl"] for r in sub})}
elig = json.load(open(elig_p))
prop = [json.loads(l) for l in open(prop_p)]
assert len(prop) == 512 and [t["rank"] for t in prop] == list(range(512))
C["pool_status"] = dict(collections.Counter(elig[str(t["rank"])] for t in prop))
kept = [t for t in prop if elig[str(t["rank"])] == "eligible"]
assert all(t["eligible"] and t.get("text") for t in kept)
with open(os.path.join(out, "targets.jsonl"), "w") as f:
    for i, t in enumerate(kept):
        f.write(json.dumps(dict(t, slot=i)) + "\n")
os.chmod(os.path.join(out, "targets.jsonl"), 0o600)
C["eligible"] = len(kept)
C["eligible_primary_0_255"] = sum(t["rank"] < 256 for t in kept)
C["eligible_ranks_0_383"] = sum(t["rank"] < 384 for t in kept)
json.dump(C, open(os.path.join(out, "prep.json"), "w"), indent=1)
print(json.dumps(C))
