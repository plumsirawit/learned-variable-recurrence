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
    check(m["schema"] == "track-e/source-definition-detached-manifest-1")
    check(g["schema"] == "track-e/source-definition-detached-grant-1")
    for doc in (m, g):
        check(doc["batch_id"] == BATCH and doc["role"] == "source_lm" and doc["uses"] == [])
        check(doc["training_authorization"] is False and doc["release"] is False)
        check(
            doc["original_manifest"] == d.MANIFEST and doc["supplement_manifest"] == s.MANIFEST
        )
        check(doc["positive_return"] == RETURN)
    check(m["counts"] == dict(proof=0, source=13, statement=0, segment=0, transition=0))
    check(m["file"] == dict(bytes=len(data), path="grant.json", rows=13, sha256=GRANT))
    check(g["original_batch"] == d.BATCH and g["consumer_admission_required"] is True)
    original = local / "quarantine" / d.PACKET / d.BATCH
    rights = t.read(original, "rights.json")
    evidence = t.read(original, "evidence.json.xz")
    surface = t.read(
        local / "quarantine" / s.PACKET / "e-evidence-20261222-definitions-surface-01",
        "surface.json",
    )
    check(pin(rights) == g["original_rights"] and pin(evidence) == g["original_evidence"])
    check(pin(surface) == g["surface"] == s.SURFACE)
    parts = [t.read(original, "screening.json"), rights, lzma.decompress(evidence), surface]
    indexes = [{r["id"]: r for r in json.loads(x)["records"]} for x in parts]
    check(all(set(x) == {r["handle"] for r in rows} for x in indexes))
    ids = sorted(r["id"] for r in g["records"])
    check(len(set(ids)) == len(ids) == 13)
    check(
        pin(
            encode(
                dict(
                    schema="source-definition-positive/1",
                    manifest=d.MANIFEST,
                    supplement=s.MANIFEST,
                    batch_id=d.BATCH,
                    source_lm=ids,
                    uses=[],
                    training_authorization=False,
                    release=False,
                )
            )
        )
        == RETURN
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
        check(y["license"] == b["license"] == "MIT" and y["grant"] == b["grant"])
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
        transport=PACKET,
        manifest=MANIFEST,
        grant=GRANT,
        positive_return=RETURN,
        producer=m["producer_commit"],
        roles=m["counts"],
        source_only=True,
        uses=[],
        admitted=0,
        training_authorization=False,
        release=False,
    )
