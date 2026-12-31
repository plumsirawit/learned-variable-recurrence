"""v2 driver re-baseline vs v1 (port) re-baseline on 4.37 (Dante, after check-in 63). Per cell (checkpoint x panel):
verified v1/v2, paired gained/lost items, remaining solved-but-unverified (v2), and how many searches ever hit a cold
verification failure. Aggregates only.
  python3 -I pe_rb437v2_analyze.py RESULTS_DIR OUT.json
"""
import glob, json, os, sys

R, out = sys.argv[1:3]
PARENTS = ["d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run"]


def load(d):
    rs = {}
    for p in glob.glob(os.path.join(R, d, "shard*.jsonl")):
        for l in open(p):
            r = json.loads(l); rs[r["rel"]] = r
    return rs


rows, lost_any = [], False
for p in PARENTS:
    for kind in ("parent", "student", "control"):
        lab = p if kind == "parent" else f"r2_{kind}_{p}"
        for panel in ("valid", "dev"):
            a, b = load(f"rb437_{panel}_{lab}"), load(f"rb437v2_{panel}_{lab}")
            com = set(a) & set(b)
            row = dict(panel=panel, arch="R-LN-21M" if "rln" in p else "D8-42M", seed=p.split("_")[1], kind=kind,
                       n_v1=len(a), n_v2=len(b), n_common=len(com),
                       ver_v1=sum(bool(a[k].get("verified")) for k in com), ver_v2=sum(bool(b[k].get("verified")) for k in com),
                       gained=sum(bool(b[k].get("verified")) and not a[k].get("verified") for k in com),
                       lost=sum(bool(a[k].get("verified")) and not b[k].get("verified") for k in com),
                       unver_v1=sum(a[k].get("solved_at") is not None and not a[k].get("verified") for k in com),
                       unver_v2=sum(b[k].get("solved_at") is not None and not b[k].get("verified") for k in com),
                       vfail_searches_v2=sum((b[k].get("verification_failures") or 0) > 0 for k in com))
            lost_any |= row["lost"] > 0
            rows.append(row)
tot = {}
for r in rows:
    k = f'{r["panel"]}|{r["arch"]}'
    t = tot.setdefault(k, dict(cells=0, ver_v1=0, ver_v2=0, gained=0, lost=0, unver_v1=0, unver_v2=0))
    t["cells"] += 1
    for f in ("ver_v1", "ver_v2", "gained", "lost", "unver_v1", "unver_v2"): t[f] += r[f]
fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f: json.dump(dict(cells=rows, totals=tot, lost_any=lost_any), f, indent=1)
for r in rows: print("CELL", json.dumps(r))
print("TOTALS", json.dumps(tot)); print("LOST_ANY", lost_any)
