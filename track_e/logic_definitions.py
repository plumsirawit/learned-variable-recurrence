"""YesMetaZFC source-only screening projection. No admission or proof roles."""

import json, lzma
from . import definition_pilot as old, definition_surface as surface, native_wave as w
from . import transport as t, native_audit as audit
from .digest_offer import encode, pin, check

PACKET = "a5ec039bc202d28f83f3c650e43fe7ab3b18b5f3505ffcec76a827f054523313"
MANIFEST = "30c8efc42f71750d7f710ce66eb6fee2eff3268600537712e2a0a3c344b37155"
SUPPLEMENT = "691359557e7862948fa457252c28fb956c407b5d7bb1d157b65d4e0f30851b84"
BATCH = "e-screen-yesmetadefinitions-20261222-01"
PRODUCER = "851f82b513f7c22e6cb587a592163e3617a288e5"


EXTRA = {
    "pilotextension": (
        "e883e5101e37cd9f4f82527f0dbc0ba980abc53c0afaef1766cddab2884d14b6",
        "714496177c4abe65751a332e7078c5914bc92a8409719d208dfde57146d92bcd",
        "8e30a1f1f38b3ffcd15238702db7703277731bc73caeaaaaa68f5c231d094767",
        66,
        6,
        31,
    ),
    "volume": (
        "4efb6bf299faf79e26b6a960d45f968e69f120cd6dee75565ba3d4716bbe660d",
        "cc4852775c7ff93a3be7deba28c3066a5b2eee87f604db794f9618eed83bc5ec",
        "407590a6ee6f515ae48b8cf98cc8c700225b6eb6b0d04c3ec74703850ad6f953",
        213,
        4,
        191,
    ),
}


def bind(private, guard, suffix=""):
    packet, expected, supplement, attempts, aliases, count = (
        EXTRA[suffix] if suffix else (PACKET, MANIFEST, SUPPLEMENT, 66, 4, 18)
    )
    batch = BATCH.replace("definitions-", "definitions" + suffix + "-")
    folder, _ = w.w.packet(private, packet, guard)
    base = folder / batch
    extra = folder / f"e-evidence-20261222-yesmetadefinitions{suffix}-surface-01"

    def manifest(root, expected):
        data = t.read(root, "manifest.json")
        check(pin(data) == expected)
        doc = json.loads(data)
        check(doc["batch_id"] == batch and doc["producer_commit"] == PRODUCER)
        parts = {}
        for spec in doc["files"]:
            raw = t.read(root, spec["path"])
            check(len(raw) == spec["bytes"] and pin(raw) == spec["sha256"])
            if spec["path"] == "evidence.json.xz":
                stream = lzma.LZMADecompressor(memlimit=256 << 20)
                raw = stream.decompress(raw, max_length=16 << 20)
                check(
                    stream.eof
                    and not stream.unused_data
                    and pin(raw) == doc["evidence_uncompressed_sha256"]
                )
            parts[spec["path"]] = json.loads(raw)
        return doc, parts

    m, parts = manifest(base, expected)
    u, supp = manifest(extra, supplement)
    s, g, e = [parts[k] for k in ("screening.json", "rights.json", "evidence.json.xz")]
    d = supp["surface.json"]
    for doc in (m, u, s, g, e, d):
        check(
            doc["batch_id"] == batch
            and doc["uses"] == []
            and doc["training_authorization"] is False
        )
    check(
        m["schema"] == "track-e/source-definition-pilot-1"
        and m["renderer"] == "original-simple-definition-v1"
    )
    check(
        s["schema"] == "track-e/source-definition-screen-1"
        and g["schema"] == "track-e/source-definition-candidate-rights-1"
    )
    check(
        m["attempts"] == attempts
        and m["alias_holds"] == aliases
        and len(e["holds"]) == attempts - count
    )
    check(u["schema"] == "track-e/source-definition-surface-manifest-1")
    check(d["schema"] == "track-e/source-definition-surface-supplement-1")
    check(
        u["original_manifest"] == d["original_manifest"] == expected
        and d["original_screening"] == pin(encode(s))
    )
    check(
        u["complete"] == u["records"] == m["screening_candidates"] == count and u["held"] == 0
    )
    if suffix == "volume":
        from . import logic_volume

        v, root, idx = logic_volume.index(private, guard)
    else:
        v = w.inventory(private, guard, "logic")
        root, idx = audit.index(private, guard, "YesMetaZFC")
    check(v["revision"] == audit.sources.PROJECTS["YesMetaZFC"][1])
    check(v["source_license"] == idx["LICENSE"] and v["source_notice_sha256"] == idx["NOTICE"])
    check(not v["external_packages"] and v["compiler"]["release"] == audit.mc.assets.ARCHIVE)
    check(v["environment"]["library"] == pin(encode(v["library_files"])))
    out = []
    for row, grant, record in zip(s["records"], g["records"], e["records"], strict=True):
        guard()
        check(
            row["id"] == grant["id"] == record["id"]
            and row["source_id"] == grant["source_id"] == record["source_id"]
        )
        src = record["review"]["source"]
        f = record["review"]["file"]
        check(
            not any(
                x["uses"]
                for x in (row, grant, record, record["result"], record["review"], src, f)
            )
        )
        check(
            row["kind"] == "source"
            and grant["review"] == "GREEN-candidate"
            and grant["consumer_admission_required"] is True
        )
        check(
            row["role"] == grant["permitted_use_after_screening"] == "source_lm"
            and grant["license"] == f["license"] == "Apache-2.0"
        )
        check(grant["evidence"] == pin(encode(record)) and record["project"] == "YesMetaZFC")
        check(
            src["origin"] == "lanxinge/YesMetaZFC"
            and src["revision"] == v["revision"]
            and src["teacher"] is None
            and src["permission"]
        )
        check(
            pin(record["review"]["license_text"].encode())
            == grant["grant"]
            == src["license"]
            == idx["LICENSE"]
        )
        check(pin(src["original_notice"].encode()) == src["notice_sha256"] == idx["NOTICE"])
        check(
            src["environment"] == [v["compiler"], v["environment"]]
            and src["closure_plan"] == v["build_plan"]["selection"]
        )
        check(
            src["compiler_dependency_review"]
            == pin(encode(v["compiler_dependency_review"]) + b"\n")
        )
        path = record["path"]
        meta = v["source_records"][path[:-5].replace("/", ".")]
        check(
            meta["role"] == "mathematical"
            and meta["base"] == "native"
            and meta["path"] == f["upstream_path"] == path
        )
        check(
            idx[path] == meta["sha256"] == f["sha256"]
            and f["review"] == "candidate"
            and f["attribution"]
        )
        raw = t.read(root, f["sha256"])
        check(raw.startswith(f["notice"].encode()))
        rec = old.project(row, grant, record, raw, parsed=bool(suffix))
        rec["name_start"] = record["result"]["span"]["name_start"] - row["span"][0]
        out.append(rec)
    check(len({r["handle"] for r in out}) == len(out) == count)
    guard()
    return surface.project(out, e["records"], d, guard)
