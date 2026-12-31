"""Bind the source-only pilot to the pinned original bytes. No training exports."""

import json
import lzma
from . import released, released_deps, transport as t, evidence_join as ej
from .digest_offer import pin, check, encode

PACKET = "9d98530289fac170370aa6f0afc12079f3d96cea77d4db30d67cf120731af2cb"
MANIFEST = "3972a562169ad62507ef828efb13c4c2841336546020bfd257ea9e584f20733c"
BATCH = "e-screen-definitionspilot-20261222-01"
LIBS = {k: released.LIBS[k] for k in ("ErdosPosa", "PivotGray")}
LIBS["BHPT"] = "168a15905ad87cac4e78b8517a6cdca36a7290b8c46a503260f607dc8a95b517"


def bind(private, guard):
    root = t.stage(private / "direct22", PACKET, guard) / BATCH
    raw = t.read(root, "manifest.json")
    check(pin(raw) == MANIFEST)
    m = json.loads(raw)
    check(
        m["schema"] == "track-e/source-definition-pilot-1"
        and m["renderer"] == "original-simple-definition-v1"
    )
    check(
        m["producer_commit"] == "3f31de1f67fffcd1e27f15d77dfdf5b16320aa92"
        and m["attempts"] == 32
        and m["alias_holds"] == 8
    )
    parts = {}
    for f in m["files"]:
        b = t.read(root, f["path"])
        check(pin(b) == f["sha256"] and len(b) == f["bytes"])
        if f["path"].endswith(".xz"):
            dec = lzma.LZMADecompressor(memlimit=256 << 20)
            b = dec.decompress(b, max_length=16 << 20)
            check(
                dec.eof and not dec.unused_data and pin(b) == m["evidence_uncompressed_sha256"]
            )
        parts[f["path"]] = json.loads(b)
    s, g, e = [parts[k] for k in ("screening.json", "rights.json", "evidence.json.xz")]
    for doc in (s, g, e, m):
        check(
            doc["batch_id"] == BATCH
            and not doc["uses"]
            and doc["training_authorization"] is False
        )
    check(
        s["schema"] == "track-e/source-definition-screen-1"
        and g["schema"] == "track-e/source-definition-candidate-rights-1"
    )
    check(len(e["holds"]) == 8 and len(s["records"]) == m["screening_candidates"] == 24)
    root = private / "released_dependencies"
    origin = "jamesyc/proofs"
    idx = released_deps.validate(root, origin, guard)
    out = []
    for row, grant, record in zip(s["records"], g["records"], e["records"], strict=True):
        guard()
        check(
            row["id"] == grant["id"] == record["id"]
            and row["source_id"] == grant["source_id"] == record["source_id"]
        )
        check(
            not any(r["uses"] for r in (row, grant, record, record["result"], record["review"]))
        )
        check(
            row["kind"] == "source"
            and grant["review"] == "GREEN-candidate"
            and grant["consumer_admission_required"] is True
        )
        check(
            row["role"] == grant["permitted_use_after_screening"] == "source_lm"
            and grant["license"] == "MIT"
        )
        check(grant["evidence"] == ej.digest(record))
        src = record["review"]["source"]
        file = record["review"]["file"]
        check(
            src["origin"] == origin
            and pin(record["review"]["license_text"].encode())
            == grant["grant"]
            == src["license"]
        )
        released.validate_origin(
            dict(src, project=record["project"]), record["path"], file, libraries=LIBS
        )
        check(idx[file["upstream_path"]] == file["sha256"])
        raw = t.read(root, file["sha256"], 4 << 20)
        out.append(project(row, grant, record, raw))
    check(len({x["handle"] for x in out}) == 24)
    guard()
    return out


def project(row, grant, record, raw, *, parsed=False):
    """Verify exact byte, original and fresh typed-value bindings after a source review."""
    src = record["review"]["source"]
    file = record["review"]["file"]
    check(pin(raw) == file["sha256"])
    result = record["result"]
    span = result["span"]
    a, b = row["span"]
    check(
        0
        <= a
        == span["start"]
        < span["name_start"]
        < span["name_end"]
        <= b
        == span["stop"]
        <= len(raw)
    )
    check(
        pin(raw[:a]) == span["prefix"]
        and pin(raw[a:b])
        == span["declaration"]
        == row["rendered_sha256"]
        == result["rendered_sha256"]
    )
    check(
        record["source_anchor"]
        == dict(revision=src["revision"], path=file["upstream_path"], start=a, stop=b)
    )
    check(result["family"] == row["family"] and row["structural"] == result["structural"])
    first, second = [q["receipt"] for q in result["checks"]]
    check(
        first["qualified"] != second["qualified"]
        and dict(first, qualified=second["qualified"]) == second
    )
    check(set(first["axioms"]) <= ej.AXIOMS)
    for key in ("type", "value"):
        check(ej.digest(first[key]) == row["structural"][key])
    check(row["structural"]["value"] == row["formal_body_sha256"])
    text = raw[a:b].decode()
    if parsed:
        check(
            text.startswith(("def ", "abbrev ", "noncomputable def ", "noncomputable abbrev "))
        )
    else:
        check(text.startswith(("def ", "abbrev ")) and text.count(":=") == 1)
    check(
        not any(tok in text for tok in ('"', "/-", "-/", "--", "#", "sorry", "unsafe", "admit"))
    )
    return dict(
        handle=row["id"],
        binding=ej.digest([row, grant]),
        family=ej.digest([first["type"], first["value"]]),
        text=text,
        name_end=span["name_end"] - a,
        structural=row["structural"],
        receipt=first,
    )
