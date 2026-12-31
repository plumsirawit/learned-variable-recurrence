"""Supplement only. Reconstruct parser token arrays directly from immutable Lean bytes."""

import json
import lzma
from . import definition_pilot as old, release_wave, transport as t
from .digest_offer import check, encode, pin

PACKET = "bac78aee754f2cda512058a594f3d7dbd14da481e899787bd4217ec89668be31"
MANIFEST = "bca05fb07b9ae44ccf126a8c3090cd3af3857bd24b179f5d1f1fa343399e7431"
SURFACE = "885934ec097f4740ab776e74b539e4481c4f9db51296e9208a1338c11aa6cce3"


def recover(raw, start, stop, ranges):
    tokens = []
    cursor = start
    for a, b in ranges:
        check(type(a) is int and type(b) is int and cursor <= a <= b <= stop)
        check(not raw[cursor:a].strip())
        if a < b:
            tokens.append(raw[a:b].decode())
        cursor = b
    check(not raw[cursor:stop].strip() and tokens)
    return tokens


def bind(private, guard):
    rows = old.bind(private, guard)
    root, _ = release_wave.packet(private, PACKET, guard)
    folder = root / "e-evidence-20261222-definitions-surface-01"
    m = t.read(folder, "manifest.json")
    d = t.read(folder, "surface.json")
    check(pin(m) == MANIFEST and pin(d) == SURFACE)
    manifest, surface = json.loads(m), json.loads(d)
    check(manifest["producer_commit"] == "ebd0bd336be1efd89a2edeb5661d879a24b82d49")
    check(manifest["complete"] == 24 and manifest["held"] == 0 and manifest["records"] == 24)
    check(manifest["schema"] == "track-e/source-definition-surface-manifest-1")
    check(surface["schema"] == "track-e/source-definition-surface-supplement-1")
    for doc in (manifest, surface):
        check(not doc["uses"] and doc["training_authorization"] is False)
        check(doc["original_manifest"] == old.MANIFEST and doc["batch_id"] == old.BATCH)
    source = private / "direct22/quarantine" / old.PACKET / old.BATCH
    screening = json.loads(t.read(source, "screening.json"))
    check(surface["original_screening"] == pin(encode(screening)))
    evidence = json.loads(lzma.decompress(t.read(source, "evidence.json.xz")))["records"]
    return project(rows, evidence, surface, guard)


def signature(v, row, start):
    """Recover the name by its original byte range before dropping any modifiers."""
    tokens = v["signature_tokens"]
    offset = int(tokens[0] == "noncomputable")
    check(tokens[offset] in {"def", "abbrev"} and len(tokens) >= offset + 2)
    lo, hi = v["ranges"]["header"][offset + 1]
    check(hi - start == row["name_end"] and lo - start == row.get("name_start", lo - start))
    check(tokens[offset + 2 :] == v["parameter_type_tokens"])


def project(rows, evidence, surface, guard):
    for row, r, v in zip(rows, evidence, surface["records"], strict=True):
        guard()
        check(v["token_profile"] == "lean-parser-token-arrays-v1" and not v["uses"])
        check(row["handle"] == r["id"] == v["id"] and r["source_id"] == v["source_id"])
        check(v["prior_receipt"] == pin(encode(r)) and v["source_anchor"] == r["source_anchor"])
        check(v["family"] == r["result"]["family"])
        raw = row["text"].encode()
        check(pin(raw) == v["rendered_sha256"])
        start = v["source_anchor"]["start"]
        ranges = v["ranges"]
        a, b = ranges["assignment"]
        check(0 < a - start < b - start < len(raw) and raw[a - start : b - start] == b":=")
        for k, lo, hi, target in (
            ("header", 0, a - start, "signature_tokens"),
            ("body", b - start, len(raw), "body_tokens"),
        ):
            local = [(i - start, j - start) for i, j in ranges[k]]
            check(recover(raw, lo, hi, local) == v[target])
        signature(v, row, start)
        row.pop("name_start", None)
        row["tokens"] = {
            "type": v["parameter_type_tokens"] or v["signature_tokens"],
            "value": v["body_tokens"],
        }
        row["binding"] = pin(encode([row["binding"], v]))
    return rows
