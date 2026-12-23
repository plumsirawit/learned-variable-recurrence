"""Independent join of the fixed joint cohorts. No student selection."""

from collections import defaultdict
import json
from . import fast_joint as f, transport as t
from .digest_offer import check, pin, encode


def development(private, guard):
    return cohort(private, guard, "development")


def cohort(private, guard, split):
    check(split in ("development", "validation"))
    r = f.r
    base, pins = r.link.w.packet(private, f.PACKET, guard)
    (file,) = [base / k for k, v in pins.items() if v == f.PLAN]
    data = t.read(file.parent, file.name)
    check(pin(data) == f.PLAN)
    plan = json.loads(data)
    check(
        plan["producer_plan"] == f.PRODUCER
        and not plan["uses"]
        and plan["training_authorization"] is False
    )
    mods = [m for m in plan["modules"] if m["role"] == split]
    check(len(mods) == len({m["path"] for m in mods}) == 4)
    by_path = defaultdict(list)
    for i in range(4):
        guard()
        label, _, _, _, packet, _, _ = r.link.SCOPES[i]
        folder, hashes = r.link.w.packet(private, packet, guard)
        name = f"e-evidence-20261222-{label}-01"
        (c,) = r.link.ej.archive(
            folder / name, hashes[name + "/manifest.json"], "crosswalk.json.xz", 1
        )
        for m in mods:
            if m["batch"] != c["batch"]:
                continue
            review = c["source_reviews"][m["review"]]
            check(m["offer_manifest"] == hashes[c["batch"] + "/manifest.json"])
            check(pin(encode(review)) == m["review"] and c["staging"] == m["stage"])
            check(not review["uses"] and review["teacher"] is None)
            for q in c["strict"]:
                x = q["row"]["local_receipt"]
                if x["path"] == m["path"]:
                    by_path[m["path"]].append((q, x))
    out = []
    ids = set()
    for m in mods:
        guard()
        project = {"geometry": "DifferentialGeometry", "classfield": "Nyll"}[
            m["source"]
        ]
        revision = r.prepare87.manifest()["inputs"][project]["revision"]
        raw = t.read(private / ("recovery87-" + revision), m["source_sha256"])
        check(pin(raw) == m["source_sha256"])
        entries = by_path[m["path"]]
        expected = {a["key"]: a for a in m["targets"]}
        check(len(entries) == len(expected) == m["attempts"] == len(m["targets"]))
        check(
            m["prefix_bytes"] == max(x["offsets"][-1] for q, x in entries) <= len(raw)
        )
        owners = {}
        for q, x in entries:
            a = expected.pop(x["key"])
            check(a["evidence"] == q["evidence"]["member"] == pin(encode(q["row"])))
            check(
                a["outer"] == q["row"]["syntax"] and a["type"] == pin(encode(q["type"]))
            )
            check(a["name"] == x["name"] and a["offsets"] == x["offsets"])
            check(
                m["environment"] == x["environment"]
                and q["row"]["parent"] == m["review"]
            )
            check(
                q["evidence"]["role"] == "proof_supervision"
                and q["row"]["role"] == "strict"
            )
            check(
                not x["uses"]
                and x["name"] not in owners
                and not any(ch.isspace() for ch in x["name"])
            )
            check(q["example_id"] not in ids and set(x["axioms"]) <= r.link.ej.AXIOMS)
            ids.add(q["example_id"])
            owners[x["name"]] = [a["type"], sorted(x["axioms"]), q["example_id"]]
        check(not expected)
        out.append(
            dict(
                project=project,
                source=m["source_sha256"],
                path=m["path"],
                owners=owners,
                attempts=m["attempts"],
                wanted=list(r.rr.targets(raw, entries).values()),
            )
        )
    check(len(ids) == (49 if split == "development" else 21))
    return out
