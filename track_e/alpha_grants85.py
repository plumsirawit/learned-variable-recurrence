"""Bind the two AlphaCentauri grant roles to local screening and source evidence."""

import json
from . import alpha_definitions84 as a, breadth_grants as g, alpha_build84 as b
from .digest_offer import check, encode, pin, validate
from . import extended_link as link, transport as t

SPEC = (
    "alphacentauripilot", 32, 102,
    "93f87b88bef0c4435360fa10afcf19b469ea708e63d0a91f4a9e08682230500f",
    "3007fd32079bb136bf871a093113de08f8ae99af76e071d02cc5f505ac428156",
    "e2b6f1d10647cb018c5e6fa6ae852787dc0fc529471a9427c2f19ee58b34d4ef",
    "acb49bce015852f7625c49420e498105ed9f4e58",
)


def selected(private, guard):
    label, _, slot, _, packet, grant, _ = SPEC
    native, base, idx, notices = a.verified_sources(private, guard)
    r = native
    rec = dict(index=pin(encode(idx)), license=r["source_license"],
               library=pin(encode(r["library_files"])))
    claim = g.verify_source(private, guard, SPEC, a.a.ORIGIN, a.a.REV, rec, base, "index.json")
    check(claim["offered"] == 221 and claim["selected"] == 48)
    check(len(notices) == 10 and not any(v["uses"] for v in notices.values()))
    entry = json.loads((a.a.f.e.REPORTS / "screening32.json").read_bytes())[label]
    receipt = claim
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
        check(r["dependency_notices"] == notices)
        raw = t.read(base, f["sha256"], 4 << 20)
        marker = parser["modules"][x["path"]]
        check(pin(raw[: marker["prefix_end"]]) == marker["prefix_sha256"])
        state = link.ej.reconstruct(q, x, r, f, raw, [])
        example, audit, receipt_row = g.original_offer.render(q, raw, x, r)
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
