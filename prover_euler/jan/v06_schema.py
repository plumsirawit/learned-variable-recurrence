"""Inspect v0.6 freeze-01 parquet schemas (private output; Slurm CPU)."""
import glob, json, os, sys
import pyarrow.parquet as pq
root = sys.argv[1]
for c in sorted(os.listdir(os.path.join(root, "data"))):
    fs = sorted(glob.glob(os.path.join(root, "data", c, "freeze-01", "*.parquet")))
    if not fs: continue
    rows = sum(pq.ParquetFile(f).metadata.num_rows for f in fs)
    pf = pq.ParquetFile(fs[0]); md = pf.metadata
    print(f"== {c}: files {len(fs)} rows {rows} rowgroups(first) {md.num_row_groups} bytes {sum(os.path.getsize(f) for f in fs)}")
    print("   schema:", [(f.name, str(f.type)) for f in pf.schema_arrow])
    t = pf.read_row_group(0).slice(0, 2).to_pylist()
    for r in t:
        print("   ex:", json.dumps({k: (v[:160] if isinstance(v, str) else (v[:3] if isinstance(v, list) else v)) for k, v in r.items()}, ensure_ascii=False, default=str)[:1500])
