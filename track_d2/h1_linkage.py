"""Check the two H1 evidence layers in place. Export aggregate counts only."""

from collections import Counter
import json
from track_e import evidence_join as ej, paired79, paired81, paired84
from . import formalmath_research_join as mr
from .formalmath_subset import replay
from .formalmath_overlap import review
from .h1_delivery import guard, require, store, t, pin, PRIVATE, OUT, PIN, reserve


def cohorts():
    yield "infinitary", replay.link.linked(PRIVATE, guard, replay.link.SCOPES[0])[0]
    for spec in [
        review.g.e.EXPANSION,
        *[v for v in review.g.BATCHES if v[1] == review.PROJECT],
    ]:
        yield "overlaps", review.g.selected(PRIVATE, guard, spec)[0]
    for label in mr.LABELS:
        if label == paired84.RESEARCH[0]:
            rows, _ = paired84.selected(PRIVATE, guard)
        elif label == paired81.RESEARCH[0]:
            rows, _ = paired81.selected(PRIVATE, guard, paired81.RESEARCH)
        else:
            (spec,) = [v for v in paired79.BATCHES if v[0] == label]
            rows, _ = paired79.selected(PRIVATE, guard, spec)
        yield "research", rows


def check():
    guard()
    store.guard()
    raw = (OUT / "fm_three1.json").read_bytes()
    require(pin(raw) == PIN)
    h = json.loads(raw)["manifest"]
    root = t.private(PRIVATE / ("fm-three-" + h))
    doc = t.read(root, "manifest.json")
    require(pin(doc) == h)
    expected = {"infinitary": 23, "overlaps": 195, "research": 1071}
    members = {}
    for stem, n in expected.items():
        name = stem + "-attribution.json"
        raw = t.read(root, name)
        require(pin(raw) == json.loads(doc)["files"][name])
        side = json.loads(raw)
        members[stem] = {v["sha256"]: (side["revision"], v) for v in side["members"]}
        require(len(members[stem]) == n)
    result = Counter()
    for stem, rows in cohorts():
        guard()
        for q, x, r, f, _, _, status in rows:
            uid = x["declaration"]
            if uid not in members[stem]:
                continue
            revision, v = members[stem].pop(uid)
            row = q["row"]
            keys = row["compiled_keys"]
            a, b = x["offsets"]
            split = row["syntax"]["assignment"][1]
            require(
                status == "lexical_pass" and revision == r["revision"] == x["revision"]
            )
            require(f["sha256"] == v["source_sha256"] and row["local_receipt"] == x)
            require(v["offsets"] in ([a, b], [a, split, b]))
            require(v["original_receipt"] == ej.receipt(q) == q["receipt_sha256"])
            require(v["structural"] == ej.digest(q["type"]) == keys["tagged"])
            require(keys["local"] == x["normalized"])
            result[stem] += 1
    require(result == expected and not any(members.values()))
    store.guard()
    return result


if __name__ == "__main__":
    with reserve("eo_h1linkage", 150, 1):
        print(check(), flush=True)
