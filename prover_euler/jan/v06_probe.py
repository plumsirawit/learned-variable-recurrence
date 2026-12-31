"""v0.6 field value counts (first shard per config) + Numina cross-config cluster overlap (all shards). Private."""
import collections, glob, os, sys
import pyarrow.parquet as pq, pyarrow.compute as pc
root = sys.argv[1]
CFG = sorted(c for c in os.listdir(os.path.join(root, "data")) if glob.glob(os.path.join(root, "data", c, "freeze-01", "*.parquet")))
def files(c): return sorted(glob.glob(os.path.join(root, "data", c, "freeze-01", "train*.parquet")))
for c in CFG:
    f = files(c)[0]; pf = pq.ParquetFile(f); names = pf.schema_arrow.names
    cols = [x for x in ("atom_v11", "atom_class", "screen_status", "is_duplicate_helper", "family_weight_representative",
                        "licence", "source", "lvr_historical_split", "vacuity_status", "region", "is_original", "is_substantive") if x in names]
    t = pf.read_row_group(0, columns=cols)
    print(f"== {c} (first row group, {t.num_rows} rows)")
    for x in cols:
        vc = pc.value_counts(t[x]).to_pylist()
        vc = sorted(vc, key=lambda d: -d["counts"])[:8]
        print(f"   {x}: " + ", ".join(f"{d['values']}={d['counts']}" for d in vc))
clusters = {}
for c in CFG:
    if c == "mathlib": continue
    s = set()
    for f in files(c):
        s.update(pq.read_table(f, columns=["problem_cluster_id"])["problem_cluster_id"].unique().to_pylist())
    clusters[c] = s; print(f"CLUSTERS {c} {len(s)}")
nu = clusters.get("numina", set())
other = set().union(*[v for k, v in clusters.items() if k != "numina"])
perm_other = set().union(*[v for k, v in clusters.items() if k not in ("numina", "nemotron_cc_by_sa")])
print("NUMINA_SHARED_ANY", len(nu & other), "NUMINA_SHARED_PERMISSIVE", len(nu & perm_other))
for k, v in clusters.items():
    if k != "numina": print("  shared with", k, len(nu & v))
