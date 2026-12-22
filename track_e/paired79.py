"""Verify the five screening28 grant pairs against their own frozen inventories."""

from . import expansion as e, breadth_grants as g, transport as t
from .digest_offer import check, pin, encode

REGISTER = "978e933b5748d2ce7f5b8c5b05a8d71f26fa14b9c2103a58025bb23949c054b0"
PRODUCER = "168efbeee75afd24f38ff0de31c416bdd5b0179f"
BATCHES = [
    [
        "axelresearchexpansion",
        "MathResearch",
        "expansion",
        94,
        "f7a06cbfbd2b69fb356a3881a3de76ba6220c2060aa52ebe8e592e2773f2cd7c",
        "c2b37b1d30db6885c5d9a9cb29babe5ac863709bb7e1e0034bebdfd372f5e9b0",
        130,
    ],
    [
        "axeloverlapsvolume",
        "ExactOverlaps",
        "volume",
        95,
        "a7cb8a3a5a73798ac44bbe11cd55debe61d757f4dca25c48cbddb8d647a28ee6",
        "596ab32d6642179aa5aea5d60e666092706d09bde5780e28ea9252ce20470ad0",
        51,
    ],
    [
        "axelresearchvolume",
        "MathResearch",
        "volume",
        96,
        "e07585d8bde062427b526f441dc3e421e9ce45abc9c2ce6c59cca3d829a6f7f4",
        "53f59dfe2eb0a972c65df4d8720ecde190342c0b49d0b1e1abc55a5661a2911c",
        367,
    ],
    [
        "foundationpilot",
        "Foundation",
        "foundation",
        97,
        "15cb1ed9877315f39c113733372607f6ddaf1d9600b3b70cb0081f2b9f102320",
        "b9ef768e46bc67fd5636b6bb9a64eb990df37b873f9bbe6852f3d0c7784c1099",
        67,
    ],
    [
        "axeloverlapswide",
        "ExactOverlaps",
        "wide",
        98,
        "1ffb85376e9b5a987be19fd02f79fbba307aeb942a090648b0984eb698a5ab98",
        "0dc07f8205cee09531573a0a5e0108767ace8c04b17217bc59b1725a54ae9776",
        5,
    ],
]


def scope(row):
    label, project, stage, slot, packet, grant, count = row
    check(row in BATCHES)
    return [label, 28, slot, REGISTER, packet, grant, PRODUCER]


def verify(private, guard, row):
    guard()
    spec = scope(row)
    label, project, stage, slot, packet, grant, count = row
    doc = e.inventory(private, guard, stage)
    r, paths, _, _ = e.inspect(doc, stage, project)
    base = t.private(private / ("original78-" + r["source_revision"]))
    index = "index-" + stage + ".json"
    check(t.read(base, index) == encode(paths))
    for h in paths.values():
        guard()
        check(pin(t.read(base, h, 4 << 20)) == h)
    rec = dict(
        index=pin(encode(paths)), license=r["source_license"], library=r["environment"]["library"]
    )
    report = g.verify_source(
        private, guard, spec, r["origin"], r["source_revision"], rec, base, index
    )
    check(report["selected"] == count)
    guard()
    return t.put(private, "preflight79-" + label + ".json", encode(report))


def source(native, r, path, file, idx):
    alpha = native["project"] == "AlphaCentauri"
    foundation = native["project"] == "Foundation"
    upstream = file["upstream_path"]
    if alpha:
        from . import alpha83
        check((native["origin"], native["source_revision"]) == (alpha83.ORIGIN, alpha83.REV))
        check(path == upstream and path.startswith("AlphaCentauri/") and path.endswith(".lean"))
        check(r["derived_build_plan"] == native["build_plan_sha256"])
        check(r["source_manifest"] == native["configuration"]["original_manifest_sha256"])
    else:
        check(e.source_path(upstream, foundation) == path)
    check(file["sha256"] == idx[upstream])
    check(file["attribution"] and not file["notice"] and file["review"] == "candidate")
    check(r["teacher"] is None and not r["uses"] and r["permission"] and not file["uses"])
    check(r["project"] == native["project"] and r["origin"] == native["origin"])
    check(
        r["revision"] == native["source_revision"]
        and r["source_dir"] == native["configuration"]["source_dir"]
    )
    check(r["environment"] == [native["compiler"], native["environment"]])
    check(
        r["license"]
        == native["source_license"]
        == idx["LICENSE"]
        == (e.APACHE if foundation or alpha else e.c.MIT)
    )
    check(file["license"] == ("Apache-2.0" if foundation or alpha else "MIT"))


def selected(private, guard, row):
    """Reconstruct both roles from original files and positive handles only."""
    import json
    from . import extended_link as link
    from .digest_offer import validate

    if row == e.EXPANSION:
        spec = row
        stage, project = "expansion", "ExactOverlaps"
        raw = (e.REPORTS / "expansion78.json").read_bytes()
        check(pin(raw) == "51be6734c33bed336d0262c640425798ec22b62f6728da3944380abf60e13632")
        receipt = json.loads(raw)["scopes"][stage][project]["paired"]
    else:
        spec = scope(row)
        project, stage = row[1:3]
        raw = t.read(private, "preflight79-" + row[0] + ".json")
        check(pin(raw) == PREFLIGHT[row[0]])
        receipt = json.loads(raw)
    label, n, slot, register, packet, grant, producer = spec
    check(
        receipt["transport"] == grant
        and receipt["producer"] == producer
        and receipt["screen"] == packet
    )
    raw = (e.REPORTS / f"screening{n}.json").read_bytes()
    check(pin(raw) == register == receipt["register"])
    entry = json.loads(raw)[label]
    native, idx, _, _ = e.inspect(e.inventory(private, guard, stage), stage, project)
    base = t.private(private / ("original78-" + native["source_revision"]))
    check(t.read(base, "index-" + stage + ".json") == encode(idx))
    check(pin(t.read(base, idx["LICENSE"])) == idx["LICENSE"])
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


PREFLIGHT = {
    "axeloverlapsvolume": "dcd04368654f67ccd9d763cafab6740885b630ff38deced15fbffccee935027f",
    "foundationpilot": "247988588c800f9481f707a5a1840a7a0311435d78a7eceb56b4ab9407f055a5",
    "axelresearchexpansion": "f86e1a11983868c42bb7096276c8b6fbc5b2101ecb9be81a9e47dc49e3962890",
    "axeloverlapswide": "02c5d85acda48e99f11005bb264ce0e35195200cbac53d46eb692e507f4ca70d",
    "axelresearchvolume": "bcb648313d9976dbf2c03167dc5dd5dee8f4c61ff91ab3d0a274c5a307e4aba0",
}
