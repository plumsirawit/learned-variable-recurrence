"""Screening29 and screening30 grants. No authorization to train."""

import json
from . import expansion as e, breadth_grants as g, transport as t
from . import foundation_definitions, extended_link as link
from .digest_offer import check, pin, encode, validate

RESEARCH = [
    "axelresearchwide", 29, 99,
    "ba13b3cd56576c6c1b73686c7ae6ba3278a21fb7f6703e43322a7f3290120548",
    "25c05553baaddceb360dbfdadd3e1cce6bab0c39d9cd7c8957cce1fe7fa73de3",
    "80d11bcaaa06239272daef567a7691fba5beb8df2452c0d9c46fc45078f4ef29",
    "43046dfe36bb6b44538a2423f7025cb5f17095f2",
]
FOUNDATION = [
    "foundationexpansion", 30, 100,
    "54f356b494d7c2b3c86b2e6caa20173f6c2f03804a58b67cfa2bfed6c2dbc43d",
    "2f1e50b31b0cc35f6592ff01df0e55b0f07a1af0c53e2e80db5b30653edf4d77",
    "2c6c0a8fe7a3ecdb3fd42a898d125b0d01b07dd16601878ddae8708abb36f2c3",
    "361c31a1c58bd6faa3d3a7ac35ed1212fd1c96dc",
]


def selected(private, guard, spec):
    guard()
    check(spec in (RESEARCH, FOUNDATION))
    label, n, slot, register, packet, grant, producer = spec
    if spec == FOUNDATION:
        native, base, idx, notices = foundation_definitions.verified_sources(private, guard)
        index = "index-foundationexpansion.json"
        count = 534
    else:
        doc = e.inventory(private, guard, "wide")
        native, idx, _, _ = e.inspect(doc, "wide", "MathResearch")
        base = t.private(private / ("original78-" + native["source_revision"]))
        index = "index-wide.json"
        count = 333
    check(t.read(base, index) == encode(idx))
    rec = dict(index=pin(encode(idx)), license=native["source_license"],
               library=native["environment"]["library"])
    receipt = g.verify_source(private, guard, spec, native["origin"], native["source_revision"],
                              rec, base, index)
    check(receipt["selected"] == count)
    raw = (e.REPORTS / f"screening{n}.json").read_bytes()
    check(pin(raw) == register == receipt["register"])
    entry = json.loads(raw)[label]
    folder, pins = g.w.packet(private, packet, guard)
    name = f"e-evidence-20261222-{label}-01"
    (c,) = link.ej.archive(folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
    check(len(c["source_reviews"]) == 1)
    batch = folder / c["batch"]
    positives = g.screen_subset.load(
        batch, private / "screening2" / f"additional{slot}.json", entry
    )
    records = {u["handle"]: u for u in validate(entry["offer"], t.read(batch, "screen.jsonl.gz"))}
    root, hashes = g.w.packet(private, grant, guard)
    name = f"e-original-{label}-20261222-01"
    parser = json.loads(t.read(root, name + ".parser.json"))
    rows = []
    views = []
    for q in c["strict"]:
        guard()
        handle = q["evidence"]["handle"]
        rec = records.pop(handle)
        if handle not in positives:
            continue
        check(positives.pop(handle) == link.ej.digest(q["evidence"]))
        x, r, f = link.repository_match(q, rec, c, idx, native=native)
        if spec == FOUNDATION:
            check(r["dependency_notices"] == notices)
            check(r["source_signal_review"] == foundation_definitions.SIGNALS)
            check(r["metamath_fv3_receipt"] == foundation_definitions.METAMATH)
        raw = t.read(base, f["sha256"], 4 << 20)
        marker = parser["modules"][x["path"]]
        check(pin(raw[: marker["prefix_end"]]) == marker["prefix_sha256"])
        state = link.ej.reconstruct(q, x, r, f, raw, [])
        example, audit, receipt_row = g.original_offer.render(q, raw, x, r)
        # The legacy renderer labels every source Apache. Preserve the actual
        # grant checked against the original repository and each role graph.
        views.append((example, dict(audit, rights=f["license"]), receipt_row))
        rows.append((q, x, r, f, c, entry, state))
    check(not records and not positives and len(rows) == entry["retained"] == receipt["selected"])
    for kind, role in (("original", "proof_supervision"), ("source", "source_lm")):
        name = f"e-{kind}-{label}-20261222-01"
        check(hashes[name + "/manifest.json"] == receipt["manifests"][role])
        view = views if kind == "original" else [g.source_lm.project(x) for x in views]
        g.source_lm.commitments(
            root / (name + ".rows.json"), hashes[name + ".rows.json"], view, len(c["strict"])
        )
    return rows, receipt
