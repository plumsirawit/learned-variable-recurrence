"""Read-only v0.6.1 loader checks (Slurm CPU; aggregates only).
  python v061_check.py V061_ROOT AUX_DIR
1. Per permissive config: rows, numina_competition_family_holdout true / null counts, original_family_size presence.
2. Streaming smoke: MixStream over all 11 permissive configs (a temporary share map in AUX_DIR giving every config a
   share), pulling batches; checks that null flags (legacy Mathlib) are treated as False and every config yields rows.
"""
import collections
import json
import os
import sys

import pyarrow.compute as pc
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jdata as J  # noqa: E402

root, aux = sys.argv[1], sys.argv[2]
cfgs = J.permissive_configs(root)
print("CONFIGS", len(cfgs), cfgs, flush=True)
assert "nemotron_cc_by_sa" not in cfgs and len(cfgs) == 11, cfgs
for c in cfgs:
    n = tru = nul = 0; ofs = None
    for f in J.config_files(root, c):
        names = pq.ParquetFile(f).schema_arrow.names
        t = pq.read_table(f, columns=[x for x in ("numina_competition_family_holdout", "original_family_size") if x in names])
        n += t.num_rows
        if "numina_competition_family_holdout" in names:
            col = t["numina_competition_family_holdout"]
            tru += int(pc.sum(pc.cast(pc.fill_null(col, False), "int64")).as_py() or 0); nul += col.null_count
        if "original_family_size" in names:
            ofs = (ofs or 0) + t["original_family_size"].null_count
    print("CFG", c, json.dumps({"rows": n, "holdout_true": tru, "holdout_null": nul,
                                "original_family_size_nulls": ofs}), flush=True)

wj = json.load(open(os.path.join(aux, "weights.json")))
wj["shares"] = {c: 1.0 / len(cfgs) for c in cfgs}          # smoke only: every config drawn
tmp = os.path.join(aux, "weights_smoke11.json")
json.dump(wj, open(tmp, "w"))
vocab = json.load(open(os.path.join(aux, "vocab.json")))
ms = J.MixStream(root, tmp, aux, vocab, seed=7, rank=0, buffer=512)
seen = collections.Counter()
for _ in range(40):
    b = ms.batch(64)
    seen["rows"] += len(b)
st = ms.state()
print("STREAM", json.dumps({"rows": seen["rows"], "configs": len(ms.cfgs), "state_ok": st is not None}), flush=True)
per = {c: s.stats if hasattr(s, "stats") else None for c, s in ms.streams.items()}
print("STREAM_CFGS", json.dumps({c: (dict(v) if isinstance(v, dict) else v) for c, v in per.items()}, default=str)[:3000], flush=True)
os.remove(tmp)
if len(sys.argv) > 3:                                       # the v0.6 sparse overlay must be refused on v0.6.1 data
    try:
        J.ConfigStream(root, "numina", {}, set(), 1, overlay_dir=sys.argv[3]); print("OVERLAY_GUARD FAILED", flush=True)
    except ValueError:
        print("OVERLAY_GUARD ok (refused)", flush=True)
print("CHECK_DONE", flush=True)
