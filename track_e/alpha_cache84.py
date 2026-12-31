"""Bounded recovery of official archives for the AlphaCentauri source pilot."""

import json
from . import alpha83 as a, mathlib_cache as mc, cache_unpack as cu, transport as t
from .digest_offer import check, encode, pin

DOC = "1e5bc7fd01bf688bc1d988df4c12b8c9f4fc32c16184ed5daef49a3af9f4e210"
FILES = "f507edd569edc1db386b67ce761bbae2f4b55c38e34549fcab628e80092e3c42"
FOLDER = "cache84"


def inventory(private, guard):
    raw = (a.f.e.REPORTS / "deliveries83.json").read_bytes()
    check(pin(raw) == a.DELIVERIES)
    ((name, h),) = json.loads(raw)["deliveries"][a.PACKET]["manifests"].items()
    doc = a.f.e.b.read_inventory(
        private, guard, dict(packet=a.PACKET, manifests={name: dict(digest=h)}),
        "native-alphacentauri-437-inventory", 11110262,
    )
    check(pin(encode(doc)) == DOC)
    d = doc["cache"]
    check(d["origin"] == "leanprover-community/mathlib4")
    check(d["revision"] == a.f.e.ARCHIVES["foundation"][1])
    check(not d["uses"] and not d["archives"]["uses"])
    check(d["leantar"] == a.f.e.FOUNDATION_UNPACKER)
    files = d["archives"]["files"]
    check(pin(encode(files)) == FILES and len(files) == 2505)
    check(sum(v["bytes"] for v in files.values()) == 162322222)
    return doc


def download(private, guard, seconds=180):
    check(0 < seconds <= 250)
    d = inventory(private, guard)["cache"]
    files = d["archives"]["files"]
    root = t.directory(private, FOLDER)
    folder = t.directory(root, "archives")
    old = t.private(private / "foundation437" / "archives")
    for name, record in files.items():
        guard()
        if (old / t.component(name)).exists():
            raw = t.read(old, name, record["bytes"])
            check(pin(raw) == record["sha256"] and t.put(folder, name, raw) == record["sha256"])
    return mc.download_pinned(private, guard, files, FOLDER, d["revision"], DOC, 2505, seconds, 6)


def unpack(private, guard, tag, verify_only=False):
    d = inventory(private, guard)["cache"]
    files = d["archives"]["files"]
    root = t.private(private / FOLDER)
    receipt = pin(encode(dict(revision=d["revision"], inventory=DOC, archives=FILES,
                              verified=2505, bytes=162322222, admitted=0, uses=[],
                              training_authorization=False)))
    check(pin(t.read(root, "archives.json")) == receipt)
    if not verify_only:
        cu.unpack(root, guard, tag, 2505, files, receipt, private / "foundation437" / "leantar", d["leantar"])
    actual = cu.library_hashes(t.private(root / t.component(tag)), guard)
    expected = d["library_files"]
    check(actual.items() <= expected.items())
    absent = expected.keys() - actual.keys()
    miss = sorted(k for k in absent if not k.startswith(".lake/build/lib/lean/Cache/"))
    report = dict(receipt=receipt, files=len(actual), library=pin(encode(actual)),
                  missing=len(absent), nonutility=len(miss), missing_digest=pin(encode(miss)),
                  uses=[], admitted=0, training_authorization=False)
    print(report, t.put(root, tag + "-readback.json", encode(report)))
    return report
