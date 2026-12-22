"""Screening31 breadth grant. No authorization to train."""

import json
from . import expansion as e, breadth_grants as g, transport as t
from . import research82, extended_link as link
from .digest_offer import check, pin, encode, validate

RESEARCH = [
    "axelresearchbreadth", 31, 101,
    "9efa65d8dc88ceb58a965f1ef4759549a8843a24ed175ff642a87b286d7cec20",
    "88eb93dea4fda1537df75e22b65d12be02645e6735cc4d371a4faa339575aa62",
    "38c0ff6f97d890e2082e786b6bfef9b304a97d8412a02a2971f1cb2d6275caa2",
    "457818746707bed2935b423c2ef1a4cd15dd0c38",
]


def selected(private, guard):
    guard()
    spec = RESEARCH
    label, n, slot, register, packet, grant, producer = spec
    native, idx, base, *_ = research82.inventory(private, guard)
    index = "index-breadth.json"
    count = 349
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
