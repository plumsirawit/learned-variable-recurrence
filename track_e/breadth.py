"""Screening26 environment checks. External library files are digest targets only."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection, HTTPException
from time import monotonic
import json, lzma
from . import native_audit as prior, native_sources as src, release_wave, transport as t
from .digest_offer import pin, encode, check

PROJECT = "DifferentialGeometry"
TRANSFERS = "35d4e065fff5beabd731c2725238f5edfff8d1d2138c35486fbba7d1c7b48ccf"
SCOPES = [
    [
        "infinitarynative",
        25,
        86,
        "fe0faf203550819ef87fb1cd4d85977d694c64984638b0aae2cf9d591c0a848f",
        "105acab5a3e51b40b4e093672c1c2663daa4398eb8a9c98aafda44dd0499cce8",
        "d31965d4350fff394697acf2d012928e266dc4175433fe03f3b7df7a8077efa4",
        "6eb82f37917bdf0849982a6f05e8a40e54b37de2",
    ],
    [
        "yesmetapilot",
        25,
        87,
        "fe0faf203550819ef87fb1cd4d85977d694c64984638b0aae2cf9d591c0a848f",
        "e035ed7a3837e0da4b9ff3c86a21c6d6e461c5382d338bc53c67c0e99e5a21d8",
        "b914245aed2020fd5cac9bc94b3261f548743a5e8a6f5547202011df1ade765c",
        "6eb82f37917bdf0849982a6f05e8a40e54b37de2",
    ],
]
INVENTORIES = {
    "geoenv": ("released-external-cache-inventory", 23195605),
    "infenv": ("native-composite-inventory", 19774537),
    "axel_env": ("native-429-cache-inventory", 43584674),
}


def packets(private):
    raw = t.read(private, "transfers75.json")
    check(pin(raw) == TRANSFERS)
    return json.loads(raw)


def inventory(private, guard, label):
    kind, size = INVENTORIES[label]
    entry = packets(private)[label]
    return read_inventory(private, guard, entry, kind, size)


def read_inventory(private, guard, entry, kind, size):
    root, pins = release_wave.packet(private, entry["packet"], guard)
    (name,) = entry["manifests"]
    root = t.private(root / name)
    raw = t.read(root, "manifest.json")
    check(pin(raw) == entry["manifests"][name]["digest"])
    doc = json.loads(raw)
    check(
        doc["schema"] == "track-e/" + kind + "-manifest-1"
        and doc["uses"] == []
        and doc["training_authorization"] is False
    )
    (f,) = doc["files"]
    raw = t.read(root, "inventory.json.xz")
    check(
        f["path"] == "inventory.json.xz"
        and len(raw) == f["bytes"]
        and pin(raw) == f["sha256"]
        and f["uncompressed_bytes"] == size
    )
    stream = lzma.LZMADecompressor(memlimit=256 << 20)
    data = stream.decompress(raw, max_length=size + 1)
    check(
        stream.eof
        and not stream.unused_data
        and len(data) == size
        and pin(data) == f["uncompressed_sha256"]
    )
    guard()
    v = json.loads(data)
    check(
        v["schema"] == "track-e/" + kind + "-1"
        and v["uses"] == []
        and v["training_authorization"] is False
    )
    return v


def geometry(private, guard):
    doc = inventory(private, guard, "geoenv")
    (r,) = doc["records"]
    origin, rev, _, _ = src.PROJECTS[PROJECT]
    check((r["origin"], r["source_revision"], r["project"]) == (origin, rev, PROJECT))
    check(
        not any(r[k]["uses"] for k in ("compiler", "build_plan", "environment"))
        and not r["uses"]
    )
    check(
        r["compiler"]["release"] == prior.mc.assets.ARCHIVE
        and pin(encode(r["build_plan"]) + b"\n") == r["build_plan_sha256"]
    )
    base, old = prior.index(private, guard, PROJECT)
    records, previous, _ = src.scope(private, guard, PROJECT)
    check(
        r["configuration"]["lakefile_sha256"] == records[0]["configuration"]["lakefile_sha256"]
    )
    check(r["source_license"] == old["LICENSE"] == pin(r["license_text"].encode()))
    check(
        r["source_notices"]["sha256"]
        == old["NOTICE"]
        == pin(r["source_notices"]["text"].encode())
    )
    lib = r["library_files"]
    check(
        pin(encode(lib)) == r["environment"]["library"]
        and len(lib) == r["environment"]["file_count"] == 139997
    )
    cache = prior.mc.inventory(private, guard)["cache"]["library_files"]
    actual = {
        k.removeprefix(".lake/packages/mathlib/"): h
        for k, h in lib.items()
        if k.startswith(".lake/packages/")
    }
    check(actual.keys() == cache.keys())
    diff = {k for k in actual if actual[k] != cache[k]}
    check(not diff or diff == prior.pi.SIDECARS)
    prefix = src.prior.PREFIX
    paths = {
        k[len(prefix) : -6] + ".lean": h
        for k, h in lib.items()
        if k.startswith(prefix) and k.endswith(".olean")
    }
    check(
        len(paths) == 1634
        and previous.items() <= paths.items()
        and all(src.allowed(PROJECT, k) for k in paths)
    )
    check(r["source_scope"].keys() <= paths.keys())
    return r, base, old, paths, len(diff)


def recover(private, guard):
    r, base, old, paths, diffs = geometry(private, guard)
    origin, rev, _, _ = src.PROJECTS[PROJECT]
    root = t.directory(private, "breadth75-" + rev)
    order = sorted(set(paths) | {"LICENSE", "NOTICE"})
    expected = {**old, **r["source_scope"]}
    check(old.items() <= expected.items())
    deadline = monotonic() + 240

    def worker(i):
        conn = HTTPSConnection("raw.githubusercontent.com", timeout=12)
        output = {}
        try:
            for name in order[i::4]:
                guard()
                check(monotonic() < deadline)
                marker = pin(encode(name)) + ".json"
                if name in old:
                    raw = t.read(base, old[name], 4 << 20)
                elif (root / marker).exists():
                    note = json.loads(t.read(root, marker))
                    check(note["path"] == name and note["revision"] == rev)
                    raw = t.read(root, note["sha256"], 4 << 20)
                    check(pin(raw) == note["sha256"])
                else:
                    for attempt in range(2):
                        try:
                            conn.request(
                                "GET",
                                f"/{origin}/{rev}/{name}",
                                headers={"Accept-Encoding": "identity"},
                            )
                            with conn.getresponse() as reply:
                                check(reply.status == 200)
                                raw = reply.read((4 << 20) + 1)
                            break
                        except (HTTPException, TimeoutError, ConnectionError):
                            conn.close()
                            if attempt:
                                raise
                guard()
                check(0 < len(raw) <= 4 << 20 and b"\0" not in raw)
                raw.decode()
                h = pin(raw)
                check(name not in expected or expected[name] == h)
                t.put(root, h, raw)
                t.put(root, marker, encode(dict(path=name, revision=rev, sha256=h)))
                output[name] = h
        finally:
            conn.close()
        return output

    with ThreadPoolExecutor(4) as pool:
        idx = {k: h for part in pool.map(worker, range(4)) for k, h in part.items()}
    guard()
    check(set(order) == idx.keys())
    return t.put(root, "index.json", encode(idx)), len(paths), len(old) - 2, diffs
