"""Return only candidate identifiers. No protected features or source access."""

import json
from pathlib import Path
import sys
from collections import Counter

sys.path.insert(0, "/app")
from features import file_hash, h, encode, finish

from external import amendments, AMENDMENT

tags = json.loads(Path("tags").read_bytes())
pending = amendments(Path("/amendment"), file_hash) if len(tags) > 114 else {}
reserved = set()
policy = {"amendment": AMENDMENT} if pending else {}
seen = set()
stats = {}
files = []
base_types = set()
for tag in tags:
    if tag == "additional111":
        if pending or len(reserved) != 6867 or not reserved.isdisjoint(base_types | seen):
            raise ValueError("incomplete amendment")
        seen.update(reserved)
    folder = Path("/" + tag)
    r = json.loads((folder / "receipt.json").read_bytes())
    c = json.loads((folder / "input.json").read_bytes())
    if (
        r["schema"] != "screen-result/2"
        or r["input"] != h(c)
        or r["candidate"] != c["manifest"]
        or r["binding"] != c["binding"]
        or r["files"]["dispositions"] != file_hash(folder / "dispositions")
        or r["audit_families"] != min(300, r["negative_families"])
        or c["files"]["members"] != file_hash(folder / "members")
    ):
        raise ValueError("input")
    if tag == "base":
        ref = (r["index"], r["extra"])
    if ref != (r["index"], r["extra"]):
        raise ValueError("index drift")
    outputs = []
    tally = Counter()
    linked = set()
    with (folder / "dispositions").open("rb") as d, (folder / "members").open("rb") as members:
        for row, result in zip(map(json.loads, members), map(json.loads, d), strict=True):
            u, b, f, role, action = result
            if [u, b, f, role] != [row[k] for k in ("handle", "binding", "family", "role")]:
                raise ValueError("identity")
            if role == "context_only" and action != "context":
                raise ValueError("context")
            t = row["type"][0]
            key = (u, b, f, role)
            if key in pending:
                if pending.pop(key) != c["manifest"] or action != "hold" or t in reserved:
                    raise ValueError("supplement identity")
                reserved.add(t)
            if tag == "base":
                base_types.add(t)
            if tag != "base" and t in base_types:
                tally["all_base_matches"] += 1
                if action == "screen_negative":
                    tally["matched_negative"] += 1
                    continue
            if action != "screen_negative":
                if tag == "base":
                    # Only a candidate-side audit of historic exposure. Keep out of all student paths.
                    linked.add((u, action))
                continue
            if t in seen:
                tally["duplicate_type"] += 1
                continue
            seen.add(t)
            tally[role] += 1
            outputs.append([u, b, f, role])
    if tag == "base":
        Path("history").write_bytes(encode(sorted(linked)))
    file = tag + ".json"
    data = dict(
        schema="candidate-subset/2",
        manifest=c["manifest"],
        binding=c["binding"],
        comparison=file_hash(folder / "receipt.json"),
        rows=outputs,
        uses=[],
    )
    Path(file).write_bytes(encode(data) + b"\n")
    files.append(file)
    stats[tag] = tally
finish(
    dict(schema="selection/2", counts=stats, training_authorization=False, uses=[], **policy),
    [*files, "history"],
)
