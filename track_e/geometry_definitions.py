"""Original-module geometry definitions, strictly source-only screening views."""

import json, lzma
from . import definition_pilot as old, definition_surface as surface, breadth as b
from . import transport as t, project_owner as owner
from .digest_offer import encode, pin, check

PRODUCER = "1a6b479760b7679129864a1018943c8742b0befa"
INDEX = "f720dd2ed33a68cb27bbfe7ba0c4d0e9ef38815e099ad2de0a3324782fb8d1dd"
OFFERS = {"pilot": (384, 238, 45884291), "volume": (1744, 926, 195668164)}


def index(private, guard):
    v, _, previous, paths, _ = b.geometry(private, guard)
    root = t.private(private / ("breadth75-" + v["source_revision"]))
    raw = t.read(root, "index.json")
    check(pin(raw) == INDEX)
    idx = json.loads(raw)
    check(set(idx) == set(paths) | {"LICENSE", "NOTICE"} and previous.items() <= idx.items())
    check(v["source_scope"].items() <= idx.items())
    return v, root, idx


def offer(private, suffix):
    label = "geometrydefinitions" + suffix
    entry = b.packets(private)[label]
    batch = "e-screen-" + label + "-20261222-01"
    supplement = "e-evidence-20261222-" + label + "-surface-01"
    return (
        entry["packet"],
        batch,
        supplement,
        entry["manifests"][batch]["digest"],
        entry["manifests"][supplement]["digest"],
    )


def bind(private, guard, suffix):
    packet, batch, extra_name, expected, supplement = offer(private, suffix)
    attempts, count, size = OFFERS[suffix]
    folder, _ = b.release_wave.packet(private, packet, guard)
    base = folder / batch
    extra = folder / extra_name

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
                raw = stream.decompress(raw, max_length=size + 1)
                check(
                    len(raw) == size
                    and stream.eof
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
        and m["alias_holds"] == 0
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
    v, root, idx = index(private, guard)
    notices = set()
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
        check(grant["evidence"] == pin(encode(record)) and record["project"] == b.PROJECT)
        path = record["path"]
        check(src["origin"] == v["origin"] and src["revision"] == v["source_revision"])
        check(src["teacher"] is None and src["permission"])
        check(
            src["original_module"] == path[:-5].replace("/", ".")
            and src["semantic_module_profile"] == "approved-original-module-v1"
        )
        check(src["environment"] == [v["compiler"], v["environment"]])
        check(
            pin(record["review"]["license_text"].encode())
            == grant["grant"]
            == src["license"]
            == idx["LICENSE"]
        )
        check(pin(src["original_notice"].encode()) == src["notice_sha256"] == idx["NOTICE"])
        deps = pin(encode(src["dependency_notices"]))
        if deps not in notices:
            owner.notices(private, b.PROJECT, dict(src, project=b.PROJECT))
            notices.add(deps)
        check(
            b.src.allowed(b.PROJECT, path)
            and path == f["upstream_path"]
            and idx[path] == f["sha256"]
        )
        check(f["review"] == "candidate" and f["attribution"])
        raw = t.read(root, f["sha256"])
        check(raw.startswith(f["notice"].encode()))
        rec = old.project(row, grant, record, raw, parsed=True)
        rec["name_start"] = record["result"]["span"]["name_start"] - row["span"][0]
        out.append(rec)
    check(len({r["handle"] for r in out}) == len(out) == count)
    guard()
    keep = []
    holds = {}
    for rec, record, view in zip(out, e["records"], d["records"], strict=True):
        guard()
        try:
            keep.extend(surface.project([rec], [record], dict(records=[view]), lambda: None))
        except ValueError:
            holds[rec["handle"]] = "parser_surface"
    guard()
    check(len(keep) + len(holds) == count and keep)
    t.put(private, "held75-" + suffix + ".json", encode(holds))
    return keep
