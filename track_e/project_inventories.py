"""Read-only cross-check of the five project libraries and their common cache."""

import json
import lzma
from pathlib import Path
from . import release_wave as rw, transport as t, mathlib_cache as mc, cache_unpack
from .digest_offer import pin, encode, check

PACKETS = [
    [
        20,
        "25fc0fc5fd44aa570ad57df6961d7dbfcf24ff889833f2f8884f251e185ad32d",
        "aba848ef22b26ceefca97f09d27863a4be893eeb03729609e7822ce11e31cb95",
    ],
    [
        21,
        "dcca1ca00024b3e85aca6de77dbf7cfc7e3b7d835f90ebb0f9652deb7b2f4009",
        "308da2789ec454c0e8b97a21d6149ffe9aa8c62e4427f54447e7925083f32f46",
    ],
]
GRANTS = "b11f64f6162625489649df2efec2e564df9cb1df2b5266e4f7617f2493ea8b6a"
SCOPES = [
    [
        "mathfinvolume",
        20,
        75,
        "f79728ff5f54e46e272b8823affc16c8e7b351630b8222276a7db400366d2930",
        "f2682054fbd23b02c305e657ea98ec9b051239f701a8856fe754254c0e9a2f8d",
        "521fcaf112f977a3cec474c76f8da51a4802d04688fe51ea7f89b14f582e9a7e",
        "9ec08b536ca052b9ff15fbc2c561622f285e9367",
    ],
    [
        "differentialnative",
        20,
        76,
        "f79728ff5f54e46e272b8823affc16c8e7b351630b8222276a7db400366d2930",
        "4ab16c5a8e12c12c49d090f05d18f3a504a7ee4c234429f0aebfbcc61a4f0048",
        "693aaecc5b65d27a527d7ad40434c03c91ddc931ecd127956223e49caf38d5c7",
        "9ec08b536ca052b9ff15fbc2c561622f285e9367",
    ],
    [
        "classfieldclean",
        20,
        77,
        "f79728ff5f54e46e272b8823affc16c8e7b351630b8222276a7db400366d2930",
        "52be276c8ee8ccd620ad748f3768728c2fd5cfd55429119fa751ac7def1fefcd",
        "45149787cae81766d2162a8f163a0ccd0b924b093cc8fe095793285c7643f4a3",
        "9ec08b536ca052b9ff15fbc2c561622f285e9367",
    ],
    [
        "differentialscale",
        21,
        78,
        "005df01689691813e43e4f10816e9aeb3a1365cddb29427bcd09a484d804c597",
        "4dbb8ba348898ad0bf15283c6edfbf4dba1b512521ae3fb7f9bece79eeec8872",
        "b0083da299d214e5116646fc3b1c26e15274b653cc6f961d1041019b537536c4",
        "e7ff0a8b49c8d9f9451d69aeae483c75925a3535",
    ],
    [
        "classfieldpartial",
        21,
        79,
        "005df01689691813e43e4f10816e9aeb3a1365cddb29427bcd09a484d804c597",
        "13ff5d42c98cdfce0615310c71799a2daf8eddd44c62cb9ca22fe4189f9e7dd5",
        "836f7ae72e00710364adb0951f463ced3bbe6a52a978d95e2e63039f5bd57432",
        "e7ff0a8b49c8d9f9451d69aeae483c75925a3535",
    ],
]
SIDECARS = {
    ".lake/build/lib/lean/Mathlib/Analysis/Convex/Slope.ir.sig.hash",
    ".lake/build/lib/lean/Mathlib/Topology/Order/Real.olean.hash",
}


def compare(library, official):
    """Compare actual content hashes, ignoring only the two differing Lake metadata files."""
    deps = {
        k.removeprefix(".lake/packages/mathlib/"): v
        for k, v in library.items()
        if k.startswith(".lake/packages/")
    }
    check(sum(k.startswith(".lake/packages/") for k in library) == len(deps))
    check(official.keys() <= deps.keys())
    diff = {k for k, h in official.items() if deps[k] != h}
    check(diff == SIDECARS)
    return sum(k.endswith(".olean") for k in official)


def load(private, guard, n, packet, manifest):
    root, _ = rw.packet(private, packet, guard)
    r = root / f"e-evidence-20261222-screen{n}-environments-01"
    m = t.read(r, "manifest.json")
    check(pin(m) == manifest)
    m = json.loads(m)
    check(
        m["schema"] == "track-e/released-external-cache-inventory-manifest-1"
        and m["uses"] == []
        and m["training_authorization"] is False
    )
    (f,) = m["files"]
    raw = t.read(r, "inventory.json.xz")
    check(
        f["path"] == "inventory.json.xz"
        and len(raw) == f["bytes"]
        and pin(raw) == f["sha256"]
        and f["uncompressed_bytes"] <= 64 << 20
    )
    dec = lzma.LZMADecompressor(memlimit=256 << 20)
    data = dec.decompress(raw, max_length=f["uncompressed_bytes"] + 1)
    check(
        dec.eof
        and not dec.unused_data
        and len(data) == f["uncompressed_bytes"]
        and pin(data) == f["uncompressed_sha256"]
    )
    obj = json.loads(data)
    check(
        obj["schema"] == "track-e/released-external-cache-inventory-1"
        and not obj["uses"]
        and obj["training_authorization"] is False
    )
    return obj


def verify(private, guard):
    ledger = Path(__file__).resolve().parents[1] / "reports/track_e/lineage.json"
    grants = json.loads(ledger.read_bytes())["external_roles_70"]
    check(pin(encode(grants)) == GRANTS)
    cache = mc.inventory(private, guard)["cache"]
    base = (
        private
        / "direct22/quarantine"
        / mc.inv.PACKET
        / "e-evidence-20261222-economics-cache-inventory-01"
    )
    prev = json.loads(t.read(base, "manifest.json"))
    files = cache["library_files"]
    official = {
        k: h for k, h in files.items() if not k.startswith(".lake/build/lib/lean/Cache/")
    }
    check(pin(encode(official)) == cache_unpack.LIBRARY)
    out = {}
    for n, packet, manifest in PACKETS:
        guard()
        obj = load(private, guard, n, packet, manifest)
        a = obj["cache_reference"]
        check(
            a["uses"] == []
            and a["prior_transport"] == mc.inv.PACKET
            and a["prior_manifest"] == mc.inv.MANIFEST
        )
        check(
            a["prior_inventory"] == prev["files"][0]["sha256"]
            and a["library"] == pin(encode(files))
        )
        check(
            a["archive_receipt"] == cache["unpack"]["archive_receipt"]
            and a["unpack_receipt"] == pin(encode(cache["unpack"]) + b"\n")
        )
        check(
            a["source_revision"] == mc.REVISION
            and a["archives"] == 9117
            and a["files"] == 118755
        )
        for v in obj["records"]:
            guard()
            label = v["batch"].split("-")[2]
            check(label not in out and label in {scope[0] for scope in SCOPES if scope[1] == n})
            check(
                not v["uses"]
                and not v["build_plan"]["uses"]
                and v["compiler"]["release"] == mc.assets.ARCHIVE
            )
            check(pin(v["license_text"].encode()) == v["source_license"])
            check(pin(encode(v["build_plan"]) + b"\n") == v["build_plan_sha256"])
            lib = v["library_files"]
            check(pin(encode(lib)) == v["environment"]["library"] == grants[label]["library"])
            check(v["cache_overlap"] == dict(different_oleans=0, equal_oleans=9135))
            check(compare(lib, files) == 9135 and compare(lib, official) == 9117)
            out[label] = dict(
                packet=packet,
                manifest=manifest,
                revision=v["source_revision"],
                origin=v["origin"],
                plan=v["build_plan_sha256"],
                library=grants[label]["library"],
                license=v["source_license"],
                files=len(lib),
                local_dependency_modules=9117,
                review=v["source_review_sha256"],
                uses=[],
                admitted=0,
            )
    check(out.keys() == grants.keys())
    return out
