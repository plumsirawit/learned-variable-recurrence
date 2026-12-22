"""Audit the detached source-only grant. Never emit student bytes or proof credit."""

import json
import lzma
from . import definition_pilot as d, definition_surface as s, transport as t
from .digest_offer import pin, encode, check

PACKET = "51e33c1a9c6ac5c5ed331d8bf16e36ef5c08c3cebad548b750ae544bf31e7237"
MANIFEST = "ffb72a3926bdf0135e7ca7fcd665e2b290b6746f6f2f92f63e1e902476129bc8"
GRANT = "5df1cef393c344406878ed8774f85f9dfccaace7f57c75c55e35db4fb6eda318"
RETURN = "193619965ee51c9c7afdec744da60c788ad6764ffd94477dee6cd5a812f1d5f0"
BATCH = "e-source-definitionspilot-20261222-01"


def verify(private, guard):
    guard()
    rows = s.bind(private, guard)
    local = private / "direct22"
    root = t.stage(local, PACKET, guard) / BATCH
    raw = t.read(root, "manifest.json")
    data = t.read(root, "grant.json")
    check(pin(raw) == MANIFEST and pin(data) == GRANT)
    m, g = json.loads(raw), json.loads(data)
    check(m["producer_commit"] == "1387d216797ebe8a54952fd0d49216cc84d1e747")
    original = local / "quarantine" / d.PACKET / d.BATCH
    rights = t.read(original, "rights.json")
    evidence = t.read(original, "evidence.json.xz")
    surface = t.read(
        local / "quarantine" / s.PACKET / "e-evidence-20261222-definitions-surface-01",
        "surface.json",
    )
    check(pin(rights) == g["original_rights"] and pin(evidence) == g["original_evidence"])
    check(pin(surface) == g["surface"] == s.SURFACE)
    return detached(
        guard,
        rows,
        raw,
        data,
        original,
        rights,
        evidence,
        surface,
        packet=PACKET,
        manifest=MANIFEST,
        grant=GRANT,
        returned=RETURN,
        batch=BATCH,
        source=d.BATCH,
        main=d.MANIFEST,
        supplement=s.MANIFEST,
        license_id="MIT",
        count=13,
    )


def logic(private, guard):
    from . import logic_definitions as l, breadth

    packet = breadth.packets(private)["defgrant"]["packet"]
    batch = "e-source-yesmetadefinitions-20261222-01"
    folder, _ = breadth.release_wave.packet(private, packet, guard)
    raw, data = [t.read(folder / batch, k) for k in ("manifest.json", "grant.json")]
    m, g = json.loads(raw), json.loads(data)
    check(m["producer_commit"] == "77d16d2e79b5598f325fda025f0d048e0e383ea8")
    folder, _ = breadth.release_wave.packet(private, l.PACKET, guard)
    original = folder / l.BATCH
    rights = t.read(original, "rights.json")
    evidence = t.read(original, "evidence.json.xz")
    surface = t.read(
        folder / "e-evidence-20261222-yesmetadefinitions-surface-01", "surface.json"
    )
    check(
        pin(rights) == g["original_rights"]
        and pin(evidence) == g["original_evidence"]
        and pin(surface) == g["surface"]
    )
    return detached(
        guard,
        l.bind(private, guard),
        raw,
        data,
        original,
        rights,
        evidence,
        surface,
        packet=packet,
        manifest="c09eaa3e2e124566d416adf975c866119abc10c54598c33023b9fe274c067cfb",
        grant="69aafaba023135c3060994cea147afcae4254a3f3f6c1fe8ba6ed88267400907",
        returned="94ee5787e45e2348dafb960ec836e304657e841ea6ae9daab3d5b41ee342fb06",
        batch=batch,
        source=l.BATCH,
        main=l.MANIFEST,
        supplement=l.SUPPLEMENT,
        license_id="Apache-2.0",
        count=12,
    )


def detached(
    guard,
    rows,
    raw,
    data,
    original,
    rights,
    evidence,
    surface,
    *,
    packet,
    manifest,
    grant,
    returned,
    batch,
    source,
    main,
    supplement,
    license_id,
    count
):
    check(pin(data) == grant and pin(raw) == manifest)
    m, g = json.loads(raw), json.loads(data)
    check(m["schema"] == "track-e/source-definition-detached-manifest-1")
    check(g["schema"] == "track-e/source-definition-detached-grant-1")
    for doc in (m, g):
        check(doc["batch_id"] == batch and doc["role"] == "source_lm" and doc["uses"] == [])
        check(doc["training_authorization"] is False and doc["release"] is False)
        check(doc["original_manifest"] == main and doc["supplement_manifest"] == supplement)
        check(doc["positive_return"] == returned)
    check(m["counts"] == dict(proof=0, source=count, statement=0, segment=0, transition=0))
    check(m["file"] == dict(bytes=len(data), path="grant.json", rows=count, sha256=grant))
    check(g["original_batch"] == source and g["consumer_admission_required"] is True)
    parts = [
        t.read(original, "screening.json"),
        rights,
        lzma.decompress(evidence, memlimit=256 << 20),
        surface,
    ]
    indexes = [{r["id"]: r for r in json.loads(x)["records"]} for x in parts]
    check(all(set(x) == {r["handle"] for r in rows} for x in indexes))
    ids = sorted(r["id"] for r in g["records"])
    check(len(set(ids)) == len(ids) == count)
    check(
        pin(
            encode(
                dict(
                    schema="source-definition-positive/1",
                    manifest=main,
                    supplement=supplement,
                    batch_id=source,
                    source_lm=ids,
                    uses=[],
                    training_authorization=False,
                    release=False,
                )
            )
        )
        == returned
    )
    for y in g["records"]:
        guard()
        a, b, c, e = [idx[y["id"]] for idx in indexes]
        check(y["uses"] == [] and y["consumer_admission_required"] is True)
        check(y["proof_id"] is None and y["problem_id"] is None)
        check(
            all(
                y[k] == a[k]
                for k in (
                    "source_id",
                    "family",
                    "kind",
                    "rendered_sha256",
                    "role",
                    "structural",
                )
            )
        )
        check(y["license"] == b["license"] == license_id and y["grant"] == b["grant"])
        check(y["source_anchor"] == c["source_anchor"] == e["source_anchor"])
        checks = c["result"]["checks"]
        for key, value in (
            ("candidate_rights", b),
            ("evidence", c),
            ("source_review", c["review"]),
            ("screening_record", a),
            ("surface_record", e),
            ("original_check", checks[0]["receipt"]),
            ("fresh_check", checks[1]["receipt"]),
        ):
            check(y[key] == pin(encode(value)))
    return dict(
        transport=packet,
        manifest=manifest,
        grant=grant,
        positive_return=returned,
        producer=m["producer_commit"],
        roles=m["counts"],
        source_only=True,
        uses=[],
        admitted=0,
        training_authorization=False,
        release=False,
    )
