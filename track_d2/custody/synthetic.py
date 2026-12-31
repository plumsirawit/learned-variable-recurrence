"""Statement-only adapter. No benchmark or generator access, no proof body."""
import os

import json
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0, "/app")
from features import encode, features, file_hash, finish, h, seal, sealed

manifest = "135f46de65a7af336b26c3ec7d00932fc72d0cd7e6de5c344af9e3c1c880b90d"
if file_hash("/heads") != manifest or any(
    Path(s).exists() for s in ("/index", "/extra", "/input", "/home")
):
    raise ValueError("separation")
heads = json.loads(Path("/heads").read_bytes())
key = Path("/key").read_bytes()
# The axiom wrapper is used ONLY for type extraction in this disposable process.
# It never verifies a proof and is never rendered or returned to any model.
code = Path("/app/Types.lean").read_text().split("-- No theorem values")[0]
lines = []
for i, row in enumerate(heads):
    head = row["head"]
    if not head.endswith(" :=") or head.count(":=") != 1:
        raise ValueError("head")
    lines.append(encode("theorem candidate " + head + " by trivial"))
    code += f"\naxiom item{i} {head[:-3]}\n"
    code += f"""
run_cmd do
  let ci ← Lean.getConstInfo `item{i}
  if ci.type.hasMVar || ci.type.hasFVar || ci.type.hasLooseBVars then throwError "open"
  let us := (List.range ci.levelParams.length).map (fun j => Level.param (.num .anonymous j))
  let ty := ci.type.instantiateLevelParams ci.levelParams us
  let out := Json.arr #[toJson us.length, typ ty]
  IO.println out.compress
"""


def run(cmd, data):
    p = sp.run(cmd, input=data, capture_output=True, timeout=40)
    if p.returncode or p.stderr:
        raise ValueError("parser or elaboration", p.returncode, p.stderr[:120], p.stdout[:100])
    return list(map(json.loads, p.stdout.splitlines()))


surface = run(["/build/Surface"], b"\n".join(lines) + b"\n")
types = run([os.environ["LEAN_SYSROOT"]+"/bin/lean", "-j1", "--stdin"], code.encode())
ids = []
with open("members", "xb") as fp:
    for row, (err, tokens), ty in zip(heads, surface, types, strict=True):
        if err or len(tokens) != 1 or not tokens[0] or "by" in tokens[0]:
            raise ValueError("surface")
        item = {k: row[k] for k in ("handle", "binding", "family")}
        item["role"] = "proof_supervision"
        ids.append(list(item.values()))
        item.update(sealed(key, features(tokens[0], ty)))
        item.update(names=[seal(key, h("candidate"))], origins=[])
        fp.write(encode(item) + b"\n")
finish(
    dict(
        schema="candidate-index/2",
        key_id=h(key.hex()),
        manifest=manifest,
        members=len(ids),
        binding=h(ids),
        uses=[],
        training_authorization=False,
    ),
    ["members"],
)
