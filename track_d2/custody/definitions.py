"""Definition pilot, candidate-only. Group type and value together on a hit."""
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, "/app")
from features import encode, features, file_hash, finish, h, seal, sealed

manifest = file_hash("/definitions")
if manifest != "946aa62ebb12c30a206300688259f574bb214841ba89337fd2047312e43558aa":
    raise ValueError("unregistered definition projection")
key = Path("/key").read_bytes()
rows = json.loads(Path("/definitions").read_bytes())
probes = []
for row in rows:
    raw = row["text"].encode()
    signature, body = raw[row["name_end"]:].decode().split(":=")
    probes.extend(["theorem probe " + signature + " := by trivial",
                   "theorem probe : " + body + " := by trivial"])
# Parse only. Never execute a candidate or mount benchmark files here.
proc = subprocess.run(["/build/Surface"], input=b"".join(encode(x)+b"\n" for x in probes),
                      capture_output=True, timeout=45)
if proc.returncode or proc.stderr or len(proc.stdout.splitlines()) != len(probes):
    raise ValueError("parser")
parsed = iter(map(json.loads, proc.stdout.splitlines()))
bindings = []
incomplete = []
with open("members", "xb") as out:
    for row in rows:
        q = row["receipt"]
        for kind in ("type", "value"):
            err, heads = next(parsed)
            if err or len(heads) != 1 or not heads[0]:
                incomplete.append(row["handle"])
                continue
            feat = features(heads[0], q[kind])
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
if not bindings:
    raise ValueError("no checks")
finish(dict(schema="candidate-index/2",key_id=h(key.hex()),manifest=manifest,
            members=len(bindings),binding=h(bindings),incomplete=len(set(incomplete)),
            uses=[],training_authorization=False), ["members"])
