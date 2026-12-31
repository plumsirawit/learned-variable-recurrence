"""Source-only projection of pinned Foundation declarations for isolated custody."""

import json
import lzma
from . import foundation_expansion as env, definition_pilot as old, definition_surface as surface
from . import transport as t
from .digest_offer import check, encode, pin

PACKET = "fbc52eab0539a323481a02ad7f06436bda4e2ef8b42befd2bfee72ef2836ac47"
PRODUCER = "b96add68c1b5388ec99e99b10dbbcb5aaf829136"
BATCH = "e-screen-foundationexpansiondefinitions-20261222-01"
EXTRA = "e-evidence-20261222-foundationexpansiondefinitions-surface-01"
SIGNALS = "3c9446e00aeb3c9737cfb3b0f44a59b4cc36f57af25ade8cbb90cb5ce35dd3cd"
METAMATH = "3e0f5b2a1c83f5966a946c03502de0103a867c719bad6e5bf4f7d5cc6980390c"


def offer():
    raw = (env.e.REPORTS / "deliveries80.json").read_bytes()
    check(pin(raw) == env.TRANSPORT)
    m = json.loads(raw)["deliveries"][PACKET]["manifests"]
    check(set(m) == {BATCH, EXTRA})
    return m[BATCH], m[EXTRA]


def verified_sources(private, guard):
    doc, v, paths, _, _ = env.inventory(private, guard)
    root = t.private(private / ("original78-" + v["source_revision"]))
    check(t.read(root, "index-foundationexpansion.json") == encode(paths))
    for digest in paths.values():
        guard()
        check(pin(t.read(root, digest, 4 << 20)) == digest)
    specific = v["source_specific_reviews"]
    review = specific["review"]
    mm = specific["metamath"]
    check(not specific["uses"] and not review["uses"] and not mm["uses"])
    check(not review["training_authorization"] and not mm["training_authorization"])
    check(pin(t.encode(review)) == specific["review_sha256"] == SIGNALS)
    check(pin(t.encode(mm)) == specific["metamath_receipt_sha256"] == METAMATH)
    check(review["grant"] == paths["LICENSE"] == env.e.APACHE and review["metamath_receipt"] == METAMATH)
    check(review["revision"] == v["source_revision"] and review["origin"] == v["origin"])
    for path, record in review["records"].items():
        check(path == record["path"] and paths[path] == record["sha256"] and not record["uses"])
    for item in mm["files"].values():
        raw = t.read(private, "metamath81-" + item["sha256"])
        check(pin(raw) == item["sha256"] and len(raw) == item["bytes"])
    dependencies = doc["cache"]["dependencies"]
    check(pin(encode(dependencies)) == "0457e3b295a59986839f437e79d61078484a44479b77278a4b7f249b23ff30f9")
    notices = {}
    for k, dep in dependencies.items():
        check(not dep["uses"] and dep["license"] in {"MIT", "Apache-2.0"})
        check(pin(dep["notice"].encode()) == dep["notice_sha256"])
        notices[k] = dict(license=dep["license"], notice=dep["notice_sha256"],
                          revision=dep["package"]["revision"], uses=[])
    return v, root, paths, notices


def bind(private, guard):
    expected, supplement = offer()
    attempts, count, size = 332, 232, 10221462
    batch = BATCH
    folder, _ = env.e.b.release_wave.packet(private, PACKET, guard)
    base, extra = folder / BATCH, folder / EXTRA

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
    v, root, idx, notices = verified_sources(private, guard)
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
        check(grant["evidence"] == pin(encode(record)) and record["project"] == "Foundation")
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
        check(src["dependency_notices"] == notices)
        check(src["source_signal_review"] == SIGNALS and src["metamath_fv3_receipt"] == METAMATH)
        check(path == f["upstream_path"] and idx[path] == f["sha256"])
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
    t.put(private, "held81-foundation.json", encode(holds))
    return keep
