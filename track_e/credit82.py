"""Cross-reference an incoming diagnostic. No change to holds or admission."""

import json
from collections import Counter
from pathlib import Path

from . import release_wave as w, review81, transport as t
from .digest_offer import check, pin

PACKET = "44dbebb61ebba4d0dd530edba330ef418953fba240450fdade9dd9d2ac7acb2c"
FILES = {
    "audit.json": "38d4e96a7f01edaef6c6678adcd89b4ef496df8b3dbcbe779b968299201b8bdb",
    "review.json": "ccd145517b5a9e0e6b17099eb80eadb24acdd8cbf8210e7d339d8c321e7c2abc",
}


def compare(private, guard):
    folder, pins = w.packet(private, PACKET, guard)
    check(len(pins) == len(FILES))
    docs = {}
    for name, key in pins.items():
        path = Path(name)
        raw = t.read(folder / path.parent, path.name)
        check(pin(raw) == key == FILES[path.name])
        doc = json.loads(raw)
        check(not doc["uses"] and doc["training_authorization"] is False)
        docs[path.name] = doc
    a, b = docs["audit.json"], docs["review.json"]
    rows = {x["name"]: x for x in a["rows"]}
    check(len(rows) == len(a["rows"]) == 931 and len(b["records"]) == 2)
    check(sum(bool(z["credit"]) for z in rows.values()) == 1)
    check(sum(bool(z["unavailable"]) for z in rows.values()) == 6)
    batches, _, holds, *_ = review81.audit(private, guard, "Foundation")
    _, origin, paths, _, _, _ = review81.notation_check.inventory(private, guard)
    for record in b["records"]:
        guard()
        h = paths[record["path"]]
        check(not record["uses"] and h == record["source_sha256"] == pin(t.read(origin, h)))
    results = Counter()
    for label, (batch, _) in batches.items():
        for q, x, *_ in batch:
            if holds[label].get(q["example_id"]) == "source_review":
                z = rows[x["name"]]
                results["credit" if z["credit"] else "unknown" if z["unavailable"]
                        else "unlinked_in_producer_report"] += 1
    check(sum(results.values()) == 168)
    return dict(transport=PACKET, manifests=FILES, held=results, admitted=0, uses=[],
                independent_traversal=False, training_authorization=False, release=False)
