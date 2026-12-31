"""AlphaCentauri source-only pilot. No proof credit."""

import json
import lzma
from . import alpha_cache84 as cache, alpha83 as a, foundation_definitions as parent
from . import definition_pilot as old, definition_surface as surface, transport as t
from .digest_offer import check, encode, pin

PACKET = "3fb5e99b413bc05cdeeb4b6ab823c338e1cda6915dfcb076863f0a2410ceb6c2"
PRODUCER = "457818746707bed2935b423c2ef1a4cd15dd0c38"
BATCH = "e-screen-alphacentauridefinitions-20261222-01"
EXTRA = "e-evidence-20261222-alphacentauridefinitions-surface-01"


def offer():
    return ("4455e42214c34f4d1253b4e48e5d58292d3ebd8366cf7300e6a86e5772c03fb1",
            "5f1130f36d87c734b9a196eae0c82c1db480118d4344c6d84e923be7a4913ed1")


def verified_sources(private, guard):
    doc = cache.inventory(private, guard)
    r, idx = a.sources(private, guard)
    root = t.private(private / ("alpha83-" + a.REV))
    check(pin(t.read(private, "alpha83.json")) ==
          "899d737a57afd7158c3c37b23759d56b436e632586afee59ce99b27183515515")
    check(t.read(root, "index.json") == encode(idx))
    for h in idx.values():
        guard()
        check(pin(t.read(root, h)) == h)
    v, _, _, notices = parent.verified_sources(private, guard)
    fp = r["foundation_parent"]
    check(fp["environment"] == v["environment"] and fp["plan"] == v["build_plan"])
    check(fp["environment_sha256"] == pin(t.encode(v["environment"])))
    check(not fp["uses"] and not doc["cache"]["uses"])
    check(pin(encode(doc["cache"]["dependencies"])) ==
          "0457e3b295a59986839f437e79d61078484a44479b77278a4b7f249b23ff30f9")
    for prefix, expected, n in (
        ("foundation-expansion-build/compiler/", v["library_files"], 1924),
        ("alphacentauri-cache-unpack/compiler/", doc["cache"]["library_files"], 32825),
    ):
        libs = {k[len(prefix):]: h for k, h in r["library_files"].items() if k.startswith(prefix)}
        check(len(libs) == n and libs.items() <= expected.items())
    notices["Foundation"] = dict(environment=fp["environment_sha256"], license="Apache-2.0",
                                  notice=v["source_license"], revision=v["source_revision"],
                                  rights=fp["plan"]["rights"], uses=[])
    return r, root, idx, notices


def bind(private, guard):
    expected, supplement = offer()
    attempts, count, size = 2, 2, 146394
    batch = BATCH
    folder, _ = a.f.e.b.release_wave.packet(private, PACKET, guard)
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
        check(grant["evidence"] == pin(encode(record)) and record["project"] == "AlphaCentauri")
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
        check(src["references"] == idx["references.yml"] and src["contribution_review"] == idx["AGENTS.md"])
        check(src["source_inventory"] == v["source_inventory"])
        check(src["derived_build_plan"] == v["build_plan_sha256"])
        check(src["source_manifest"] == v["configuration"]["original_manifest_sha256"])
        check(path == f["upstream_path"] and idx[path] == f["sha256"])
        check(f["review"] == "candidate" and f["attribution"])
        raw = t.read(root, f["sha256"])
        check(raw.startswith(f["notice"].encode()))
        rec = old.project(row, grant, record, raw, parsed=True)
        rec["name_start"] = record["result"]["span"]["name_start"] - row["span"][0]
        out.append(rec)
    check(len({r["handle"] for r in out}) == len(out) == count)
    guard()
    return surface.project(out, e["records"], d, guard)
