"""Separate internal review handover from the pinned local staging build."""

from io import BytesIO
from zipfile import ZipFile
import json, re, sys

from . import scale_store as s
from .cpu_budget import reserve
from .delivery import BASE, PRIVATE, guard, json_bytes, package, require, t
from .internal_readback import digest, overlap, readback


def build(local, local_pin, review, review_pin):
    guard()
    s.guard()
    root = PRIVATE / BASE
    stage = t.private(root / local)
    h1 = t.private(root / review)
    manifest = t.read(stage, "manifest.json")
    payload = t.read(stage, "internal.zip")
    counts = readback(manifest, payload, local, local_pin, guard)
    matches = overlap(
        t.read(h1, "manifest.json"),
        t.read(h1, "review.zip"),
        review_pin,
        manifest,
        payload,
        local_pin,
        guard,
    )
    require(matches == {"whole": 1289, "source": 1289})
    with ZipFile(BytesIO(payload)) as arc:
        info = json.loads(arc.read("lineage.json"))
        require(
            info["summary"]["snapshot"] == json.loads(manifest)["summary"]["snapshot"]
        )
        entries = {
            k: arc.read(k)
            for k in ("source.jsonl", "whole.jsonl", "segment.jsonl", "tokenizer.json")
        }
    parents = info["parents"]
    require(
        len(parents) == len(s.OFFERS) + 3
        and parents[0]["parent_sha256"] == s.screened_verify.CURRENT
    )
    # Only producer-side identifiers, no selection, exclusion or grant evidence.
    parents[0]["origin"] = "v7"
    for ref, label in zip(parents[1:-2], s.OFFERS, strict=True):
        guard()
        raw = t.read(s.paths(label)[0], "manifest.json")
        require(ref["parent_sha256"] == digest(raw) == s.OFFERS[label]["pin"])
        doc = json.loads(raw)
        require(
            doc["teacher"] is None
            and doc["review"] == "GREEN"
            and not doc["training"]
            and not doc["release"]
        )
        require(
            re.fullmatch("[0-9a-f]{40}", doc["producer"])
            and re.fullmatch("[0-9a-f]{64}", doc["offer"])
        )
        require(re.fullmatch("[a-zA-Z0-9_-]+", doc["batch"]))
        require(doc.get("license") in (None, "Apache-2.0", "MIT"))
        ref.update(
            origin="E",
            batch=doc["batch"],
            producer_revision=doc["producer"],
            offer_sha256=doc["offer"],
            declared_license=doc.get("license"),
        )
    for i, ref in enumerate(parents[-2:], 1):
        ref.update(origin="H9", cohort=i)
    summary = info["summary"]
    require(summary["counts"] == counts)
    summary.update(
        scope="private-internal-review-only", h1_included=matches, parents=len(parents)
    )
    info["local_manifest_sha256"] = local_pin
    info["h1_manifest_sha256"] = review_pin
    info["pending"].extend(
        ["v7 and H9 per-source crosswalk", "legacy E license joins where null"]
    )
    entries["lineage.json"] = json_bytes(info)
    s.guard()
    return entries, summary


if __name__ == "__main__":
    batch, local, local_pin, review, review_pin = sys.argv[1:]
    require(
        batch.startswith("FM01-Z-WIDE-")
        and local.startswith("FM01-Z-INTERNAL-")
        and review.startswith("FM01-H1-Z-REVIEW-")
    )
    require(all(re.fullmatch("FM01-[A-Z0-9-]+", x) for x in (batch, local, review)))
    with reserve("eo_internalinventory", 90, 1):
        package(batch, "internal.zip", *build(local, local_pin, review, review_pin))
