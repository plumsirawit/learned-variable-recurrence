"""Remap the pinned v6 statement projection without mounting training data."""

import sys
from pathlib import Path
import json

sys.path.insert(0, "/app")
from features import file_hash, h, finish, encode, sealed, seal

receipt = Path("/offer/receipt.json")
if file_hash(receipt) != "78533e214d094651a87207c7a72e90897bf73253f2fb6a6fb3c79c672e8c3423":
    raise ValueError("input")
r = json.loads(receipt.read_bytes())
p = Path("/offer/projected")
if file_hash(p) != r["files"]["projected"]:
    raise ValueError("projection")
key = Path("/key").read_bytes()
with p.open("rb") as fp, open("members", "xb") as out:
    for row in map(json.loads, fp):
        row.update(sealed(key, {k: row[k] for k in ("surface", "type")}))
        row["names"] = [seal(key, x) for x in row["names"]]
        out.write(encode(row) + b"\n")
finish(
    dict(
        schema="candidate-index/2",
        manifest=r["manifest"],
        members=r["members"],
        binding=r["binding"],
        key_id=h(key.hex()),
        uses=[],
        scope="theorem-assignments-direct-priors-and-type-constants-no-definition-clearance",
    ),
    ["members"],
)
