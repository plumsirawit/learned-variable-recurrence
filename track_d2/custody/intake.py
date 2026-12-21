"""Independent validation and projection into keyed candidate feature space."""

import json
from pathlib import Path
import sys

sys.path.insert(0, "/app")
from features import h, encode, seal, sealed, file_hash, finish

if file_hash("/loader.py") != "69f33021363ef1105bec540a25009e03149f9e3dcd14da8ec0644b0151b07b98":
    raise ValueError("consumer")
sys.path.insert(0, "/")
from loader import receive, validate

folder = Path("/offer")
manifest = file_hash(folder / "manifest.json")
pins = json.loads(Path("/app/offers.json").read_bytes())
if manifest not in pins:
    raise ValueError("unregistered")
receipt = receive(folder, manifest)
if receipt["binding"] != pins[manifest]:
    raise ValueError("binding")
rows = validate(
    json.loads((folder / "manifest.json").read_bytes()), (folder / "screen.jsonl.gz").read_bytes()
)
key = Path("/key").read_bytes()
with open("members", "xb") as f:
    for r in rows:
        row = {k: r[k] for k in ("handle", "binding", "role", "family")}
        row.update(
            sealed(
                key,
                {"surface": [r["surface"], r["windows"]], "type": [r["structural"], r["subtrees"]]},
            )
        )
        row["names"] = [seal(key, x) for x in [r["name_hash"], *r["dependencies"]]]
        row["origins"] = [seal(key, x) for x in r["origins"]]
        f.write(encode(row) + b"\n")
finish(dict(schema="candidate-index/2", key_id=h(key.hex()), **receipt), ["members"])
