"""Reconcile original role-specific ancestry independently of text collisions."""

from collections import Counter
import json
from pathlib import Path
import sys
from track_e import paired79, paired81, paired84, original_offer, source_lm
from . import formalmath_research_join as join
from .formalmath_combined import (
    guard,
    PRIVATE,
    require,
    OUT,
    reserve,
    immutable,
    sha,
    t,
    store,
    loads,
    pin,
    encode,
)

PRIOR = "4dc85fd488d1fe55457bc6f11d64f80b52e4d270dba41c2e24ddd972961a6da8"


def run():
    guard()
    raw = (OUT / "fm_research_join1.json").read_bytes()
    require(
        pin(raw) == PRIOR and loads(raw)["implementation"] == sha(Path(join.__file__))
    )
    parent = loads(raw)
    src = join.packets()
    store.guard()
    stats = Counter()
    ancestry = {}
    for label in join.LABELS:
        guard()
        if label == paired84.RESEARCH[0]:
            rows, receipt = paired84.selected(PRIVATE, guard)
        elif label == paired81.RESEARCH[0]:
            rows, receipt = paired81.selected(PRIVATE, guard, paired81.RESEARCH)
        else:
            (spec,) = [v for v in paired79.BATCHES if v[0] == label]
            rows, receipt = paired79.selected(PRIVATE, guard, spec)
        selected = {
            q["example_id"]: (q, x, f, r) for q, x, r, f, c, entry, state in rows
        }
        require(len(selected) == len(rows))
        cohort = src["cohorts"][label]
        index = {}
        for k in cohort["candidates"]:
            item = src["candidate_records"][k]
            key = (
                item["declaration_sha256"],
                item["source_path"],
                tuple(item["offsets"]),
            )
            require(key not in index)
            index[key] = item
        matches = {}
        for name, role in [
            (label, "proof_supervision"),
            ("source_" + label, "source_lm"),
        ]:
            left, right = store.paths(name)
            manifest = t.read(left, "manifest.json")
            require(
                pin(manifest) == store.OFFERS[name]["pin"]
                and loads(manifest)["offer"] == receipt["manifests"][role]
            )
            raw = t.read(left, "ancestry.jsonl")
            require(
                raw == t.read(right, "ancestry.jsonl")
                and pin(raw) == loads(manifest)["files"]["ancestry.jsonl"]
            )
            found = {}
            for uid, eid, source_id, h in map(loads, raw.splitlines()):
                original = eid if name == label else matches[uid][0]
                q, x, f, r = selected[original]
                require(source_id == q["source_id"])
                if name != label:
                    source = t.read(
                        PRIVATE / ("original78-" + src["revision"]),
                        f["sha256"],
                        4 << 20,
                    )
                    require(pin(source) == f["sha256"])
                    e, a, rec = original_offer.render(q, source, x, r)
                    _, audit, link = source_lm.project(
                        (e, dict(a, rights=f["license"]), rec)
                    )
                    require(
                        eid == audit["example_id"]
                        and h == audit["receipt_sha256"]
                        and link["original"] == original
                    )
                    eid, h = original, link["original_receipt"]
                require(
                    h == q["receipt_sha256"]
                    and uid == x["declaration"]
                    and uid not in found
                )
                path = "formal/" + x["path"]
                item = index[uid, path, tuple(x["offsets"])]
                require(
                    item["source_sha256"] == f["sha256"]
                    and f["license"] == "MIT"
                    and x["revision"] == src["revision"]
                )
                found[uid] = [eid, h, path, x["offsets"], item["key"]]
            if name == label:
                matches = found
            else:
                require(matches == found)
        require(ancestry.keys().isdisjoint(matches))
        ancestry.update(matches)
        stats.update(selected=len(selected), bound=len(matches))
        print("verified", stats["bound"], flush=True)
    require(stats["bound"] == parent["counts"]["proofs"] == 1071)
    guard()
    digest = pin(encode(ancestry))
    t.put(PRIVATE, "fm-research-ancestry-" + digest + ".json", encode(ancestry))
    return dict(
        implementation=sha(Path(__file__)),
        parent=PRIOR,
        counts=stats,
        commitment=digest,
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = OUT / ("fm_research_members" + label + ".json")
    require(not target.exists())
    with reserve("eo_mrmembers", 155, 2):
        immutable(target, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
