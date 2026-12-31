"""Recheck all original byte spans. Keep prior holds outside detached positive returns."""

import json
from . import geometry_definitions as geo, definition_grant as grant, transport as t
from .digest_offer import check, pin, encode

SCOPES = {
    "pilot": (
        "fdc36162aca5fe30a3a1d55e06dff778c4a42ac6db16799e45f5aeb685a8c388",
        "0d1072ad50240f85de3c5e89f8ec95864e85247ecae54d5ab2cd0838117130b7",
        18,
    ),
    "volume": (
        "fb27c4dd0d8fb3f6fa7aeee5c6df7a847bb2c41820c93b943c5f96d2f9618809",
        "82794be5916d79ba5111922dba8e83b86f80d97216ffdc9f8b7ab78be444a297",
        48,
    ),
}


def canonical(raw, start, end, ranges, tokens):
    unique = set()
    repeated = 0
    for a, b in ranges:
        check(type(a) is int and type(b) is int and start <= a <= b <= end)
        if a != b:
            repeated += int((a, b) in unique)
            unique.add((a, b))
    ordered = sorted(unique)
    check(geo.surface.recover(raw, start, end, ordered) == tokens)
    return ordered, repeated


def check_held(private, suffix, rows, views, evidence, base, idx, guard):
    holds = json.loads(t.read(private, "held75-" + suffix + ".json"))
    check(len(holds) == 5 and set(holds.values()) == {"parser_surface"})
    recovered = []
    repeated = [0, 0]
    for row, v, x in zip(rows, views, evidence, strict=True):
        guard()
        check(row["id"] == x["id"] == v["id"])
        if row["id"] not in holds:
            continue
        raw = t.read(base, idx[x["path"]])
        check(pin(raw) == idx[x["path"]])
        start, end = row["span"]
        check(
            v["source_anchor"]["start"] == start
            and pin(raw[start:end]) == v["rendered_sha256"]
        )
        a, b = v["ranges"]["assignment"]
        check(start < a < b < end and raw[a:b] == b":=")
        ranges = dict(v["ranges"])
        for i, (k, lo, hi, target) in enumerate(
            [("header", start, a, "signature_tokens"), ("body", b, end, "body_tokens")]
        ):
            ordered, count = canonical(raw, lo, hi, ranges[k], v[target])
            ranges[k] = ordered
            repeated[i] += count
        span = x["result"]["span"]
        geo.surface.signature(
            dict(v, ranges=ranges),
            dict(name_start=span["name_start"] - start, name_end=span["name_end"] - start),
            start,
        )
        recovered.append((row["id"], pin(encode(v)), pin(encode(ranges))))
    check(len(recovered) == 5 and {r[0] for r in recovered} == holds.keys())
    return dict(
        recovered=5,
        repeated=repeated,
        receipt=t.put(private, "held76-" + suffix + ".json", encode(recovered)),
    )


def verify(private, guard, suffix):
    packet, returned, count = SCOPES[suffix]
    src, source, extra, main, supplement = geo.offer(private, suffix)
    batch = source.replace("e-screen-", "e-source-")
    root, hashes = geo.b.release_wave.packet(private, packet, guard)
    raw, data = [t.read(root / batch, k) for k in ("manifest.json", "grant.json")]
    check(json.loads(raw)["producer_commit"] == "bb017bdbfdd2bdc5955c80c79ca0dcc415255a49")
    g = json.loads(data)
    folder, _ = geo.b.release_wave.packet(private, src, guard)
    original = folder / source
    rights = t.read(original, "rights.json")
    evidence = t.read(original, "evidence.json.xz")
    surface = t.read(folder / extra, "surface.json")
    check(
        pin(rights) == g["original_rights"]
        and pin(evidence) == g["original_evidence"]
        and pin(surface) == g["surface"]
    )
    keep = geo.bind(private, guard, suffix)
    ids = {x["handle"] for x in keep}
    check(len(ids) == len(keep) and all(r["id"] in ids for r in g["records"]))
    records = json.loads(t.read(original, "screening.json"))["records"]
    _, base, idx = geo.index(private, guard)
    size = geo.OFFERS[suffix][2]
    stream = geo.lzma.LZMADecompressor(memlimit=256 << 20)
    content = stream.decompress(evidence, max_length=size + 1)
    check(len(content) == size and stream.eof and not stream.unused_data)
    review = check_held(
        private,
        suffix,
        records,
        json.loads(surface)["records"],
        json.loads(content)["records"],
        base,
        idx,
        guard,
    )
    check(
        {r["id"] for r in records} - ids
        == json.loads(t.read(private, "held75-" + suffix + ".json")).keys()
    )
    result = grant.detached(
        guard,
        [dict(handle=r["id"]) for r in records],
        raw,
        data,
        original,
        rights,
        evidence,
        surface,
        packet=packet,
        manifest=hashes[batch + "/manifest.json"],
        grant=hashes[batch + "/grant.json"],
        returned=returned,
        batch=batch,
        source=source,
        main=main,
        supplement=supplement,
        license_id="Apache-2.0",
        count=count,
    )
    return dict(result, held_range_audit=review)


def recovery(private, guard, suffix):
    """Reconstruct only held spans using the earlier original-source audit anchors."""
    expected = {
        "pilot": "513e87ff881e22dcee174d1d4c790d8a5ee1c14aed7575e30219bde93c2f7693",
        "volume": "354aeb3c1485dd12b2fb9623fa6ea114c30b4037c8ae112cfc0a929ce03a32d7",
    }
    raw = t.read(private, "detached76-" + suffix + ".json")
    check(pin(raw) == expected[suffix])
    audit = json.loads(raw)["held_range_audit"]
    raw = t.read(private, "held76-" + suffix + ".json")
    check(pin(raw) == audit["receipt"])
    earlier = {k: (old, new) for k, old, new in json.loads(raw)}
    packet, batch, supplement, main, extra = geo.offer(private, suffix)
    folder, pins = geo.b.release_wave.packet(private, packet, guard)
    check(
        pins[batch + "/manifest.json"] == main and pins[supplement + "/manifest.json"] == extra
    )
    _, base, idx = geo.index(private, guard)
    rows = json.loads(t.read(folder / batch, "screening.json"))["records"]
    rights = json.loads(t.read(folder / batch, "rights.json"))["records"]
    surface = json.loads(t.read(folder / supplement, "surface.json"))["records"]
    size = geo.OFFERS[suffix][2]
    stream = geo.lzma.LZMADecompressor(memlimit=256 << 20)
    content = stream.decompress(
        t.read(folder / batch, "evidence.json.xz"), max_length=size + 1
    )
    check(len(content) == size and stream.eof and not stream.unused_data)
    results = []
    for row, r, v, record in zip(
        rows, rights, surface, json.loads(content)["records"], strict=True
    ):
        if row["id"] not in earlier:
            continue
        guard()
        prior, normal = earlier.pop(row["id"])
        check(pin(encode(v)) == prior and row["id"] == r["id"] == record["id"] == v["id"])
        path = record["path"]
        raw = t.read(base, idx[path])
        rec = geo.old.project(row, r, record, raw, parsed=True)
        start, end = row["span"]
        rec["name_start"] = record["result"]["span"]["name_start"] - start
        ranges = dict(v["ranges"])
        a, b = ranges["assignment"]
        for k, lo, hi, tokens in (
            ("header", start, a, "signature_tokens"),
            ("body", b, end, "body_tokens"),
        ):
            ranges[k], _ = canonical(raw, lo, hi, ranges[k], v[tokens])
        check(pin(encode(ranges)) == normal)
        (item,) = geo.surface.project(
            [rec], [record], dict(records=[dict(v, ranges=ranges)]), guard
        )
        item["binding"] = pin(encode([prior, normal, item["binding"], expected[suffix]]))
        results.append(item)
    check(not earlier and len(results) == 5)
    return results
