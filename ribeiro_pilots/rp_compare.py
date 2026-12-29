"""hwcmp50 parity gate (spec N §4): per-item comparison of a ribeiro base run with the zahedi reference.
Keys (rel, decl, search_seed[, checkpoint]); compared fields: solved (solved_at is not None), expansions
(field given by --exp-field, default 'expansions' if present), verified. Pass iff >= 98 of 100 items identical and
the verified count is equal per checkpoint. Aggregates only on stdout.
Usage: rp_compare.py --ref REF.jsonl[,REF2] --run RUN.jsonl[,RUN2] [--exp-field F]"""
import argparse, json, collections
ap = argparse.ArgumentParser()
ap.add_argument("--ref", required=True); ap.add_argument("--run", required=True)
ap.add_argument("--exp-field", default=None); ap.add_argument("--min-identical", type=int, default=98)
A = ap.parse_args()


def load(spec):
    out = {}
    for fn in spec.split(","):
        for l in open(fn):
            r = json.loads(l); out[(r.get("checkpoint"), r["rel"], r["decl"], r["search_seed"])] = r
    return out


def key3(r, ef):
    e = r.get(ef) if ef else r.get("expansions", r.get("exp"))
    return (r.get("solved_at") is not None, e, bool(r.get("verified")))


ref, run = load(A.ref), load(A.run)
common = sorted(set(ref) & set(run))
ident = sum(key3(ref[k], A.exp_field) == key3(run[k], A.exp_field) for k in common)
ver = collections.defaultdict(lambda: [0, 0])
for k in common:
    ver[k[0]][0] += bool(ref[k].get("verified")); ver[k[0]][1] += bool(run[k].get("verified"))
ok = len(common) == 100 and ident >= A.min_identical and all(a == b for a, b in ver.values())
print(json.dumps({"items_ref": len(ref), "items_run": len(run), "common": len(common), "identical": ident,
                  "verified_ref_run": {str(k): v for k, v in ver.items()}, "gate_pass": ok}))
