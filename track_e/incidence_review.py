"""Check graph and observation links only. Never emit, execute or admit proof text."""

import json
import lzma
from pathlib import Path
import sys
from .digest_offer import check, pin, validate, parse
from .evidence_join import digest
from .original import pinned
from .round2 import REGISTER, groups
from .screen_subset import load

MANIFEST = "e5bb318309465a05c3c295b37aeaade6b4a7d03c1833c9932864f990ba77369d"


def review(private, accepted):
    root = private / "incidence_evidence"
    m = pinned(root / "manifest.json", MANIFEST)
    (f,) = m["files"]
    raw = (root / "diagnostic.json.xz").read_bytes()
    check(len(raw) == f["bytes"] and pin(raw) == f["sha256"])
    data = lzma.LZMADecompressor(memlimit=128 << 20)
    raw = data.decompress(raw, max_length=12 << 20)
    check(
        data.eof
        and not data.unused_data
        and len(raw) == f["uncompressed_bytes"]
        and pin(raw) == f["uncompressed_sha256"]
    )
    d = parse(raw.removesuffix(b"\n"))
    reg = pinned(Path(__file__).resolve().parents[1] / "reports/track_e/screening3.json", REGISTER)[
        "incidence"
    ]
    allowed = load(accepted / "incidence", private / "screening2/additional6.json", reg)
    records = validate(reg["offer"], (accepted / "incidence/screen.jsonl.gz").read_bytes())
    strategy = groups(records, allowed)
    index = {r["handle"]: r for r in records}
    check(
        d["subset"] == m["subset"] == reg["subset"]
        and d["projection"] == reg["offer"]["projection_sha256"]
    )
    check(
        d["screen"] == m["screen"] == reg["offer"]["batch_id"]
        and digest(d["lineage"]) == m["lineage"]
    )
    check(d["lineage"]["teacher"] is None)
    for node in (d, m, d["lineage"]):
        check(node["training_authorization"] is False and node["uses"] == [])
    graphs = set()
    for r in d["records"]:
        n, o = r["named"], r["original"]
        b = index.pop(r["handle"])
        check(allowed.pop(r["handle"]) == r["binding"] == b["binding"])
        check(r["template"] == b["origins"][0] and r["role"] == n["role"] == o["role"])
        check(digest(o["graph"]) == r["graph_id"] == n["key"] and n["key"] not in graphs)
        graphs.add(n["key"])
        check(
            digest(n["name"]) == b["name_hash"]
            and digest(r["observation"]["type"]) == b["structural"]
        )
        check(r["uses"] == n["uses"] == [] and o["ok"] is True and o["admission"] is False)
        for rec, name in ((n, n["name"]), (o, r["observation"]["name"])):
            fresh, original = rec["receipt"]["fresh"], rec["receipt"]["original"]
            check(original["qualified"] == name and fresh["uses"] == original["uses"] == [])
            check(original["type_sha256"] == fresh["type_sha256"])
    check(not allowed and not index and len(graphs) == 595)
    return dict(
        manifest=MANIFEST,
        register=REGISTER,
        groups=strategy,
        graphs=len(graphs),
        uses=[],
        local_proof_replay=False,
        admitted=0,
    )


if __name__ == "__main__":
    print(json.dumps(review(*map(Path, sys.argv[1:]))))
