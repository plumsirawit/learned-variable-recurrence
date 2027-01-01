"""Inspect the v0.6.1 hygiene overlay (sparse flag rows). Private; aggregates and column names only."""
import glob, os, sys
import pyarrow.parquet as pq, pyarrow.compute as pc
H = sys.argv[1]
for f in sorted(glob.glob(os.path.join(H, "*.parquet"))):
    t = pq.read_table(f)
    print("==", os.path.basename(f), t.num_rows, [(x.name, str(x.type)) for x in t.schema])
    for c in t.column_names:
        if str(t.schema.field(c).type) == "bool":
            print("   ", c, "true:", pc.sum(t[c]).as_py())
    if "source_path" in t.column_names:
        print("    source_path examples:", pc.unique(t["source_path"]).to_pylist()[:2])
