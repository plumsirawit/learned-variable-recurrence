"""Definition pilot, candidate-only. Group type and value together on a hit."""
import json
from pathlib import Path
import sys

sys.path.insert(0, "/app")
from features import encode, features, file_hash, finish, h, seal, sealed

manifest = file_hash("/definitions")
if manifest != "a5ff8e09dea94bd14374d5dfd7c36355c125762964337777369d0d0d36498039":
    raise ValueError("unregistered definition projection")
key = Path("/key").read_bytes()
rows = json.loads(Path("/definitions").read_bytes())
bindings = []
with open("members", "xb") as out:
    for row in rows:
        q = row["receipt"]
        for kind in ("type", "value"):
            tokens = row["tokens"][kind]
            if not tokens or not all(type(x) is str and x for x in tokens):
                raise ValueError("incomplete parser supplement")
            feat = features(tokens, q[kind])
            s = row["structural"]
            if feat["type"] != [s[kind], s[kind+"_subtrees"]]:
                raise ValueError("structural receipt")
            item = dict(handle=h([row["handle"], kind]), binding=row["binding"],
                        family=row["family"], role="source_lm")
            bindings.append(list(item.values()))
            item.update(sealed(key, feat))
            item["names"] = [seal(key, h(n)) for n in
                             [q["qualified"], *q["dependencies"], *q["type_refs"], *q["value_refs"]]]
            item["origins"] = []
            out.write(encode(item) + b"\n")
if len(bindings) != 48:
    raise ValueError("no checks")
finish(dict(schema="candidate-index/2",key_id=h(key.hex()),manifest=manifest,
            members=len(bindings),binding=h(bindings),incomplete=0,
            uses=[],training_authorization=False), ["members"])
