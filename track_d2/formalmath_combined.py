"""Validate a private train-only review package. No model or release permissions."""

from collections import Counter
import json
import lzma
from pathlib import Path
import sys

from track_e import math_research
from . import formalmath_overlap_evidence as oe, formalmath_evidence as ie
from .formalmath_projection import read
from .formalmath_subset import (
    guard,
    PRIVATE,
    require,
    OUT,
    reserve,
    pin,
    encode,
    immutable,
    sha,
    t,
    store,
)
from .formalmath_evidence import loads

CREDIT = "9f90ecf667060142d299958d53923e6b784647cdf671b137b2c89a116199b153"
COMB = "InfinitaryCombinatorics"
OVER = "ExactOverlaps"
PATHS = {COMB: "infinitary-train.jsonl", OVER: "overlaps-train.jsonl"}
PROJECTIONS = {
    COMB: (
        "fm_projection1.json",
        "239439a7eb66ca0f1465fb0148c7848293138e969613b6345a76729c8694cdc6",
        "fm-projection-",
        "Apache-2.0",
        "Lean 4.36.0",
    ),
    OVER: (
        "fm_overlap_projection1.json",
        "432cd9df1aae4125c25efa1527c8728973da55d92cbf7e374bac9dfc595072b6",
        "fm-overlap-projection-",
        "MIT",
        "Lean 4.29.0",
    ),
}


def credits():
    archive = PRIVATE / "direct22"
    root = archive / "inbox" / CREDIT

    def cached(k, limit):
        return t.read(root if k == "transport.json" else root / "objects", k, limit)

    record = t.receive(archive, CREDIT, cached, guard)
    require(
        record["files"] == 2
        and record["bytes"] == 9179
        and t.encode(record) == t.read(archive / "receipts", CREDIT + ".json")
    )
    files = {}
    for h, v in loads(cached("transport.json", 1 << 20))["files"].items():
        data = cached(h, v["bytes"])
        require(pin(data) == h)
        files[v["path"]] = data
    (manifest,) = [k for k in files if k.endswith("/manifest.json")]
    m = loads(files.pop(manifest))
    require(
        manifest == m["batch_id"] + "/manifest.json"
        and m["schema"] == "track-e/evidence-1"
        and not m["uses"]
        and m["training_authorization"] is False
    )
    expected = set(oe.LABELS) | {
        p + "axelresearch" + s
        for p in ("", "source_")
        for s in ("expansion", "volume", "wide", "breadth")
    }
    require(set(m["cohorts"]) == expected and len(m["cohorts"]) == 14)
    (entry,) = m["files"]
    raw = files.pop(m["batch_id"] + "/" + t.component(entry["path"]))
    require(not files and pin(raw) == entry["sha256"] and len(raw) == entry["bytes"])
    dec = lzma.LZMADecompressor(memlimit=128 << 20)
    data = dec.decompress(raw, max_length=1 << 20)
    require(
        dec.eof
        and not dec.unused_data
        and pin(data) == entry["uncompressed_sha256"]
        and len(data) == entry["uncompressed_bytes"]
    )
    doc = loads(data)
    require(
        doc["schema"] == "track-e/formalmath-project-attribution-1"
        and doc["register"] == ie.REGISTER
        and not doc["uses"]
        and doc["release_approved"] is doc["training_authorization"] is False
    )
    result = {}
    require(set(doc["sources"]) == {"research", "overlaps"})
    for tag, project, digest, origin, revision in [
        (
            "research",
            math_research.PROJECT,
            math_research.TREE,
            "math-research",
            "9a368c2e113188b54c3838c9bd1d046d67a0ca92",
        ),
        ("overlaps", OVER, oe.review.TREE, "exact-overlaps", oe.ov.join.SOURCE),
    ]:
        v = doc["sources"][tag]
        raw = t.read(PRIVATE, "tree79-" + project + ".json")
        require(pin(raw) == digest)
        tree = loads(raw)
        require(tree["sha"] == revision == v["revision"] and tree["truncated"] is False)
        blobs = {
            x["path"]: x["sha"]
            for x in tree["tree"]
            if x["type"] == "blob" and x["mode"] == "100644"
        }
        require(
            v["origin"] == "https://github.com/AxelHu/" + origin
            and v["root_grant"] == oe.review.g.e.c.MIT
        )
        require(
            v["direct_teacher_generation"] is None
            and not v["uses"]
            and v["source_scope"] == "original formal Lean code only"
        )
        require(
            v["upstream_ai_assistance"]
            == dict(
                name="Dot",
                scope="project-level credit",
                individual_contribution="unspecified",
            )
        )
        for path, row in v["readmes"].items():
            body = row["text"].encode()
            require(
                not row["uses"]
                and pin(body) == row["sha256"]
                and oe.git_blob(body) == row["blob"] == blobs[path]
            )
        text = v["readmes"]["README.md"]["text"]
        require("Dot" in text and (tag != "overlaps" or "MIT" in text))
        result[project] = dict(
            origin=v["origin"],
            revision=revision,
            scope=v["source_scope"],
            credit=v["upstream_ai_assistance"],
            readme_blob=blobs["README.md"],
            transport=CREDIT,
            source_packet=v["source_packet"],
            uses=[],
        )
    return result


def history(name, projection):
    first = name == COMB
    proof = read(
        "fm_replay2.json" if first else "fm_overlap_replay1.json", projection["replay"]
    )
    if first:
        frozen = read("fm_export3.json", proof["export"])
        package = PRIVATE / ("fm-subset-" + frozen["package"])
        require(ie.fm.recount(package, frozen["package"]) == frozen["counts"])
        meta = loads(t.read(package, "provenance.json"))
        records = {
            uid: meta[eid]
            for uid, eid, _, _ in map(
                loads, t.read(package, ie.fm.PROOF + "-ancestry.jsonl").splitlines()
            )
        }
        cache = PRIVATE / ("fm-proof-" + proof["key"])
        receipt = "sample-"
    else:
        package = PRIVATE / ("fm-overlap-" + proof["package"])
        require(oe.ov.recount(package, proof["package"]) == proof["counts"])
        records = loads(t.read(package, "provenance.json"))
        cache = PRIVATE / ("fm-overlap-replay-" + proof["engine"])
        receipt = "results-"
    raw = t.read(cache, receipt + proof["receipt"] + ".json")
    require(pin(raw) == proof["receipt"])
    sample = loads(raw)
    by_file = Counter(r["path"] for r in records.values())
    fresh = {}
    for module, result in sample.items():
        path = module if first else "formal/" + module
        require(
            result["status"] == "ok"
            and by_file[path]
            == result["passed"]
            == result["total" if first else "submitted"]
        )
        rec = result["evidence" if first else "receipt"]
        require(pin(t.read(cache, rec["output"])) == rec["output"])
        fresh[path] = rec
    require(sum(by_file[k] for k in fresh) == proof["passed"] == (23 if first else 27))
    return records, fresh


def assemble():
    guard()
    store.guard()
    credit = credits()
    files = {}
    for name, (filename, h, prefix, license_id, env) in PROJECTIONS.items():
        projection = read(filename, h)
        base = PRIVATE / (prefix + projection["manifest"])
        raw = t.read(base, "manifest.json")
        require(pin(raw) == projection["manifest"])
        plan = loads(raw)
        require(not plan["uses"] and not plan["release"] and not plan["training"])
        items = {k: t.read(base, k) for k in plan["files"]}
        require({k: pin(v) for k, v in items.items()} == plan["files"])
        rights = loads(items["attribution.json"])
        require(
            rights["license"] == license_id
            and rights["environment"] == env
            and rights["revision"] == projection["source"]
            and rights["split"] == "train"
        )
        rights["teacher"] = None
        rights["teacher_scope"] = (
            "Direct generation by Track E only. No direct teacher was reported."
        )
        if name == OVER:
            require(
                rights["origin"] == credit[name]["origin"]
                and rights["revision"] == credit[name]["revision"]
            )
            rights["upstream_ai_assistance"] = credit[name]
        records, fresh = history(name, projection)
        stem = PATHS[name].split("-")[0]
        terms = {}
        for k in ["LICENSE", "NOTICE"] if name == COMB else ["LICENSE"]:
            files[stem + "-" + k] = items[k]
            terms[stem + "-" + k] = pin(items[k])
        rights.update(
            terms=terms,
            projection=h,
            replay=projection["replay"],
            evidence=projection["evidence"],
            data=PATHS[name],
        )
        for i, row in enumerate(rights["members"]):
            v = records.pop(row["sha256"])
            require(
                row["row"] == i
                and row["source_sha256"] == v["source"]
                and row["file"] == v["path"]
                and row["offsets"] == v["offsets"]
            )
            row.update(
                original_receipt=v["receipt"],
                fresh_check=fresh.get(v["path"]),
                family_key=v["family"],
                structural=v["type_sha256" if name == COMB else "type_digest"],
            )
        require(not records)
        files[stem + "-attribution.json"] = encode(rights)
        files[PATHS[name]] = items["train.jsonl"]
    manifest = dict(
        schema="formal-math/private-review-2",
        split="train",
        data_files={"train": list(PATHS.values())},
        files={k: pin(v) for k, v in files.items()},
        training=False,
        release=False,
        uses=[],
    )
    files["manifest.json"] = encode(manifest)
    return files, credit


def reload(folder, files):
    guard()
    require({p.name for p in folder.iterdir()} == files.keys())
    require(all(t.read(folder, k) == v for k, v in files.items()))
    doc = loads(t.read(folder, "manifest.json"))
    require(
        doc["data_files"] == {"train": list(PATHS.values())}
        and not doc["training"]
        and not doc["uses"]
        and not doc["release"]
    )
    groups = []
    counts = Counter()
    for name, path in PATHS.items():
        stem = path.split("-")[0]
        rights = loads(t.read(folder, stem + "-attribution.json"))
        require(rights["data"] == path and rights["teacher"] is None)
        for k, h in rights["terms"].items():
            require(k.startswith(stem + "-") and pin(t.read(folder, k)) == h)
        rows = list(map(loads, t.read(folder, path).splitlines()))
        keys = {
            k: set()
            for k in (
                "statement",
                "proof_body",
                "pair",
                "recorded_family",
                "structural_family",
            )
        }
        for i, (row, meta) in enumerate(zip(rows, rights["members"], strict=True)):
            require(set(row) == {"statement", "proof"} and meta["row"] == i)
            x, y = row["statement"], row["proof"]
            require(
                store.formal(x)
                and store.formal(y)
                and pin((x + y).encode()) == meta["sha256"]
            )
            require(
                meta["attribution"]
                and meta["modification"]
                and len(meta["original_receipt"]) == 64
            )
            keys["statement"].add(x)
            keys["proof_body"].add(y)
            keys["pair"].add((x, y))
            keys["recorded_family"].add(meta["family_key"])
            keys["structural_family"].add(meta["structural"])
            counts["fresh" if meta["fresh_check"] else "historical_only"] += 1
            counts["rows"] += 1
        groups.append(keys)
    a, b = groups
    return dict(
        counts=counts,
        distinct={k: len(a[k] | b[k]) for k in a},
        cross_source={k: len(a[k] & b[k]) for k in a},
    )


def run(label):
    files, credit = assemble()
    digest = pin(files["manifest.json"])
    t.put(PRIVATE, "fm-attribution-" + CREDIT + ".json", encode(credit))
    original = t.directory(PRIVATE, "fm-combined-" + digest)
    clean = PRIVATE / ("fm-combined-check-" + label)
    clean.mkdir(mode=0o700)
    for k, v in files.items():
        guard()
        immutable(original / k, v)
        immutable(clean / k, t.read(original, k))
    summary = reload(clean, files)
    require(
        reload(original, files) == summary
        and summary["counts"] == dict(rows=218, fresh=50, historical_only=168)
    )
    store.guard()
    guard()
    return dict(
        **summary,
        manifest=digest,
        implementation=sha(Path(__file__)),
        parents=[v[1] for v in PROJECTIONS.values()],
        transport=CREDIT,
        files=len(files),
        bytes=sum(map(len, files.values())),
        split="train",
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[]
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = OUT / ("fm_combined" + label + ".json")
    require(not target.exists())
    with reserve("eo_fmcombined", 95, 2):
        immutable(
            target, (json.dumps(run(label), sort_keys=True, indent=2) + "\n").encode()
        )
