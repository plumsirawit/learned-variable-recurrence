"""Check the seven detached MIT role pairs. No admission or model export."""

from itertools import groupby
import json
from . import released, transport, original_offer, source_lm, wire
from .digest_offer import check, pin

PACKETS = (
    "6e3d3aa338945458f9143794c01da080c7fd077ee664a94f79c5b47bf6f99946",
    "5a101ea332e7cab324a2180a8992b0ed8a780b46e2cd97eab704bf1ec52de493",
)
PRODUCERS = (
    "9626bc3853a7964840a46221115c09649a639f19",
    "d39418f9dd2f75278dfff7d8bcede0e3c19c05c3",
    "7d87522a12a4d57659a28d97690cc0b3803ce64e",
)


def pair(private, rows, pins, *, scope=None):
    _, _, r, _, cohort, entry = rows[0]
    label = cohort["batch"].split("-")[2]
    is_old = label == "tautology"
    packet = PACKETS[int(is_old)]
    producer = PRODUCERS[2 if is_old else int(label == "jamesexppivotgray")]
    if scope is not None:
        packet, producer, libraries = scope
    else:
        libraries = released.LIBS
    sources = private / ("released_dependencies" if scope else "released_sources")
    root = transport.private(private / "direct22" / "quarantine" / packet)
    check(len(rows) == entry["retained"] and not entry["uses"])
    views = []
    for q, x, source, file, c, record in rows:
        check(c is cohort and record is entry and source["origin"] == r["origin"])
        released.validate_origin(source, x["path"], file, libraries=libraries)
        raw = transport.read(sources, file["sha256"], 4 << 20)
        released.ej.reconstruct(q, x, source, file, raw, [])
        example, audit, receipt = original_offer.render(q, raw, x, source)
        views.append((example, dict(audit, rights="MIT"), receipt))
    bindings = {}
    expected = pins[packet]
    for i, (kind, use) in enumerate(
        [("original", "proof_supervision"), ("source", "source_lm")]
    ):
        name = f"e-{kind}-{label}-20261222-01"
        raw = transport.read(transport.private(root / name), "manifest.json")
        digest = expected[name + "/manifest.json"]
        m = wire.released_manifest(
            raw,
            dict(kind="pilot", producer_commit=producer, batch_id=name, sha256=digest),
            r["environment"],
        )
        check(m["supersedes"] is None and m["split_policy_id"] == "zahedi-screen-2-subset-v1")
        check(
            m["source_revisions"] == {q["source_id"]: r["revision"] for q in cohort["strict"]}
        )
        check(m["exclusion_digest"] == entry["subset"])
        check(
            m["render_policy_id"] == ["original-declaration-byte-spans-v1", source_lm.RENDER][i]
        )
        count = entry["offer"]["roles"]["proof_supervision"]
        check(m["counts"][("proof", "source")[i]] == count)
        parts = {
            k: transport.read(root, f"{name}.{k}.json") for k in ("rights", "rows", "parser")
        }
        check(all(pin(b) == expected[f"{name}.{k}.json"] for k, b in parts.items()))
        g, parser = (json.loads(parts[k]) for k in ("rights", "parser"))
        check(g["artifact_sha256"] == parser["manifest"] == digest)
        check(parser["screening"] == cohort["batch"] and not parser["uses"])
        check(parser["profile"] == "strict-prefix-outer-declValSimple-v1")
        grants = original_offer._grants(g, m, cohort, digest, use, "MIT")
        if not i:
            first_grants = grants
            first_parser = parser
            for q, x, source, file, _, _ in rows:
                check(grants[q["source_id"]]["review"] == file)
                ev = parser["modules"][x["path"]]
                raw = transport.read(sources, file["sha256"], 4 << 20)
                check(pin(raw[: ev["prefix_end"]]) == ev["prefix_sha256"])
        else:
            check(grants == first_grants and parser == dict(first_parser, manifest=digest))
        payload = [source_lm.project(row) for row in views] if i else views
        source_lm.commitments(root / (name + ".rows.json"), pin(parts["rows"]), payload, count)
        bindings[use] = dict(manifest=digest, **{k: pin(v) for k, v in parts.items()})
    return dict(
        positive=len(rows),
        producer=producer,
        packet=packet,
        grants=bindings,
        subset=entry["subset"],
        uses=[],
        admitted=0,
    )


def inspect(private, guard):
    pins = {}
    local = private / "direct22"
    for packet in PACKETS:
        transport.stage(local, packet, guard)
        raw = transport.read(local / "inbox" / packet, "transport.json", 1 << 20)
        check(pin(raw) == packet)
        files = json.loads(raw)["files"]
        pins[packet] = {v["path"]: k for k, v in files.items()}
        check(len(pins[packet]) == len(files))
    pairs = {}
    for key, group in groupby(released.linked(private, guard), lambda row: row[4]["batch"]):
        guard()
        check(key not in pairs)
        pairs[key] = pair(private, list(group), pins)
    check(len(pairs) == 7 and sum(p["positive"] for p in pairs.values()) == 209)
    return dict(
        schema="released-grants/1",
        pairs=pairs,
        uses=[],
        admitted=0,
        training_authorization=False,
        release=False,
    )
