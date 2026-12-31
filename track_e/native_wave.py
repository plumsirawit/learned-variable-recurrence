"""Immutable native library and selection evidence. Never execute Lake or producer code."""

import json
import lzma
from . import release_wave as w, transport as t, project_inventories as pi
from .digest_offer import check, encode, pin

SCOPES = [
    [
        "differentialvolume",
        23,
        81,
        "58529b9d980839c27f240d8f7f21852fb65963f00ff0a7643189c77c07790e2c",
        "aa34c0f6e0da87e7ea51aa3e4a212e97d9108ac6c39cdd8ff81ccd3e0c816db2",
        "5d27d1934ceacae5c6ebfe61d3c3f69984f8eb997de8253408fa7bf48a83caf6",
        "95408e68372178e71dc1bb8e5514acbcaf0a1970",
    ],
    [
        "privaterecovergeometrynative",
        23,
        82,
        "58529b9d980839c27f240d8f7f21852fb65963f00ff0a7643189c77c07790e2c",
        "a29730e61bab0ad99feb0de6f315e64cac7f80cf7caaa24fca6f6e59d7d981da",
        "a77adf87af4f981dfbf294ee6639b50a6623533d71abdbf593ac63c9c1acb885",
        "95408e68372178e71dc1bb8e5514acbcaf0a1970",
    ],
    [
        "privaterecovergeometryscale",
        23,
        83,
        "58529b9d980839c27f240d8f7f21852fb65963f00ff0a7643189c77c07790e2c",
        "a71814023870bd2cc729080fcfc3cca61cf5311849eba2f9b84ff68a8ef33f45",
        "ded240bb38c7024b9764750d1fc2b1c3a9c1428cf7f847b920e79d5d8bb9e2cb",
        "95408e68372178e71dc1bb8e5514acbcaf0a1970",
    ],
    [
        "privaterecovergeometryvolume",
        23,
        84,
        "58529b9d980839c27f240d8f7f21852fb65963f00ff0a7643189c77c07790e2c",
        "19d6e943dcf79ef2be328e65d1b646d9923cd803f66f3e496a17ccc8f75451f6",
        "f7e5ba1b1dc9ed23e709449066c0a38a8be607bfc0a18505984a6890549b33a7",
        "95408e68372178e71dc1bb8e5514acbcaf0a1970",
    ],
    [
        "classfieldvolume",
        24,
        85,
        "cfc6b2805e4171219ff2dd963431b6c7b112a371491ad643db335be4bbb8c5ed",
        "eecc29611311b15228257cbf159c092979dfe868b6f82c98fed3d67be5c1dbf0",
        "e0cb375dc36bb2d5f18263c74239d574b6e5bf7f30171c6670f5d7d9336bd4f7",
        "0d55528b9cda77d155b7ffb24e46bcecb9b3a153",
    ],
]
GRANTS = "74c52ac4542db5ff1d2ea8c38ec4b395c0c9a37fbf288a6b6547f602bfb9d9a7"
INVENTORIES = {
    "geometry": (
        "e0f95a374e672a60c0043a313acd8cf2fb681cf5ddeee5baeedea0970ea8fa2b",
        "screen23-environments",
        "792693e5f4a269c8c4c625ecccb051622b678f088be689fa72a555675e8ca988",
        82690152,
    ),
    "mixed": (
        "f021bdbc39b70d42ea4dc1c9b698803e2e2cb635a2bb7b0c84eb5d0ba0068f3b",
        "classfieldvolume-infinitarynative-environments",
        "0f09fd195f4f593df9157a13562947915dd534448e7b634efb0f2068f3c7f7ce",
        41866289,
    ),
    "logic": (
        "14110e205c92116c3492c0315d40fa1880d5cda968641558c9d61473d681eb1a",
        "yesmetapilot-environment",
        "6cabb754ba7ff15baa5e295359815945817f490a4ca87eabf28da759ea69820a",
        163872,
    ),
}


EXPANSION = (
    "cb37ea49fef01500d6bd2b735103c0fe0cc3d6834188cfdb8ee184ebb48e4645",
    "yesmetadefinitionsvolume-environment",
    "1a927331711d183ac628eba2a98475ec40e137bba9932444913a4394f64ba852",
    403942,
)


def inventory(private, guard, kind, *, expansion=None):
    if expansion is not None:
        check(kind == "logic" and expansion == EXPANSION)
    packet, stem, digest, size = expansion or INVENTORIES[kind]
    folder, _ = w.packet(private, packet, guard)
    root = folder / ("e-evidence-20261222-" + stem + "-01")
    raw = t.read(root, "manifest.json")
    check(pin(raw) == digest)
    m = json.loads(raw)
    schema = "track-e/" + (
        "native-no-deps-inventory" if kind == "logic" else "released-external-cache-inventory"
    )
    check(
        m["schema"] == schema + "-manifest-1"
        and m["uses"] == []
        and m["training_authorization"] is False
    )
    (f,) = m["files"]
    data = t.read(root, "inventory.json.xz")
    check(
        f["path"] == "inventory.json.xz"
        and f["sha256"] == pin(data)
        and f["bytes"] == len(data)
        and f["uncompressed_bytes"] == size
    )
    stream = lzma.LZMADecompressor(memlimit=256 << 20)
    raw = stream.decompress(data, max_length=size + 1)
    check(
        stream.eof
        and not stream.unused_data
        and len(raw) == size
        and pin(raw) == f["uncompressed_sha256"]
    )
    guard()
    doc = json.loads(raw)
    check(
        doc["schema"] == schema + "-1"
        and doc["uses"] == []
        and doc["training_authorization"] is False
    )
    return doc
