"""Compare two received inventory manifests. Do not load any incoming executable object."""

import json
import lzma
from . import transport as t, release_wave as rw, economics_assets as ea
from .digest_offer import pin, encode, check

PACKET = "ebeac43a70a3206c0ec60cd11130bf7e62bb30043ab7ef6c983bb51da20c2128"
MANIFEST = "53fc8b8445892268200a1c26e42f03c4337ba7e855a131118a77b2b0f7ad00a3"
INVENTORY = "02d006b8fc1fd23a939b475ecc492b310e2ef71540e4bfd6a469749dd4911b51"


def compare(project, cache):
    count = 0
    for name, digest in project.items():
        if not name.startswith(".lake/packages/") or not name.endswith(".olean"):
            continue
        key = name.removeprefix(".lake/packages/mathlib/")
        check(key in cache and digest == cache[key])
        count += 1
    return count


def verify(private, guard):
    folder, _ = rw.packet(private, PACKET, guard)
    root = folder / "e-evidence-20261222-economics-cache-inventory-01"
    raw = t.read(root, "manifest.json")
    check(pin(raw) == MANIFEST)
    m = json.loads(raw)
    check(m["schema"] == "track-e/released-economics-cache-inventory-manifest-1")
    (f,) = m["files"]
    raw = t.read(root, f["path"])
    check(
        pin(raw) == f["sha256"]
        and len(raw) == f["bytes"]
        and f["uncompressed_bytes"] <= 128 << 20
    )
    dec = lzma.LZMADecompressor(memlimit=256 << 20)
    data = dec.decompress(raw, max_length=f["uncompressed_bytes"] + 1)
    check(
        dec.eof
        and not dec.unused_data
        and pin(data) == f["uncompressed_sha256"] == INVENTORY
        and len(data) == f["uncompressed_bytes"]
    )
    obj = json.loads(data)
    check(obj["schema"] == "track-e/released-economics-cache-inventory-1")
    for doc in (m, obj):
        check(doc["training_authorization"] is False and doc["uses"] == [])
    files = obj["cache"]["library_files"]
    check(len(obj["cache"]["archives"]["files"]) == 9117 and len(files) == 118755)
    results = []
    for record in obj["records"]:
        guard()
        check(
            record["source_revision"] == ea.REV
            and record["compiler"]["release"] == ea.ARCHIVE
            and not record["uses"]
        )
        library = record["library_files"]
        check(record["environment"]["library"] == pin(encode(library)))
        count = compare(library, files)
        check(record["cache_overlap"] == dict(equal_oleans=count, different_oleans=0))
        results.append([len(library), count])
    check(sorted(results) == [[8827, 671], [14521, 1071]])
    return dict(
        transport=PACKET,
        manifest=MANIFEST,
        inventory=INVENTORY,
        overlap=results,
        local_replay=False,
        uses=[],
        admitted=0,
        training_authorization=False,
    )
