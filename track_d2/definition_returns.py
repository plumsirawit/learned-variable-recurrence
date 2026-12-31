"""Convert the two frozen definition screens into positive-only source grant requests."""

import json
from collections import Counter
from .custody.features import encode, h
from .custody_return import immutable
from .custody_run import Z, private, active
from .corpus import sha
from .shards import require

RECEIPT = "5df7a656a90977e78e839161bc2875cb576ce3454c05db52eb0f2fed7c19d1c2"
PROJECTION = "30433ced13dd33abcbc7dd3b827dae994cd1edbf223ed9061ee3b74708cb03f9"


GEOMETRY_RECEIPT = "9ab45acdf03909d4cbe89ed1d1db3ec7c25d31e8980d4a89d3c726ccfb8090e4"
GEOMETRY_PROJECTION = "b068149e26390a1c96b419cef380d7835620e55358a90171b41683e39cffc27c"


FOUNDATION_PROJECTION = "2daa4bfe7ed1062ae836a1a11779843ec557221e3b53a6765ddd93c9e1dfe1b5"
FOUNDATION_RECEIPT = "4aba06445e692b0dc32e52b0b1ea5d1279ade4cae45691c03bf863000eee975c"


def decisions(*, geometry=False, foundation=False, alpha=False):
    require(sum((geometry, foundation, alpha)) <= 1)
    stem = "definition75" if geometry else "definition74"
    expected, projection, total, held = (
        (GEOMETRY_RECEIPT, GEOMETRY_PROJECTION, 66, 1088)
        if geometry
        else (RECEIPT, PROJECTION, 213, 9)
    )
    if alpha:
        stem = "definition84"
        expected = "28f4cad09a46600c18b5cc0f387ad6251cbdd6b6f5a3a8559ebadbab263a5600"
        projection = "9aa671d50709ce12e571f2b9f2711561b77a094aa10ac346b6553377f62a724d"
        total, held = 2, 0
    if foundation:
        stem = "definition81"
        expected, projection, total, held = FOUNDATION_RECEIPT, FOUNDATION_PROJECTION, 117, 115
    active()
    root = private(Z / "work" / (stem + "_result"))
    receipt = private(root / "receipt.json")
    require(sha(receipt) == expected)
    info = json.loads(receipt.read_bytes())
    src = private(Z / "accepted" / (stem + ".json"))
    require(
        info["candidate"] == sha(src) == projection and info["audit_families"] == total
    )
    require(not info["manual_pairs"] and not info["scoring"] and not info["model_uses"])
    data = private(root / "dispositions")
    require(sha(data) == info["files"]["dispositions"])
    records = json.loads(src.read_bytes())
    lines = iter(data.read_bytes().splitlines())
    result = {}
    for row in records:
        key = row["handle"]
        require(key not in result)
        actions = set()
        for role in ("type", "value"):
            ident, binding, family, objective, action = json.loads(next(lines))
            require(
                (ident, binding, family, objective)
                == (h([key, role]), row["binding"], row["family"], "source_lm")
            )
            actions.add(action)
        require(actions in ({"hold"}, {"screen_negative"}))
        result[key] = "preliminary" if actions == {"screen_negative"} else "hold"
    require(
        next(lines, None) is None
        and Counter(result.values()) == Counter(preliminary=total, hold=held)
    )
    active()
    immutable(Z / "accepted" / (stem + "-dispositions.json"), encode(result))
    return result


def prepare(private_root, guard):
    from track_e import logic_definitions as d

    result = decisions()
    requests = {}
    all_rows = []
    for suffix in ("pilotextension", "volume"):
        guard()
        rows = d.bind(private_root, guard, suffix)
        all_rows.extend(rows)
        ids = sorted(r["handle"] for r in rows if result[r["handle"]] == "preliminary")
        _, manifest, supplement, *_ = d.EXTRA[suffix]
        requests[suffix] = dict(
            schema="source-definition-positive/1",
            manifest=manifest,
            supplement=supplement,
            batch_id=d.BATCH.replace("definitions-", "definitions" + suffix + "-"),
            source_lm=ids,
            uses=[],
            training_authorization=False,
            release=False,
        )
    require(h(all_rows) == PROJECTION)
    guard()
    return requests


def geometry_requests(private_root, guard):
    from track_e import geometry_definitions as d

    result = decisions(geometry=True)
    raw = private(Z / "accepted" / "definition75.json").read_bytes()
    rows = json.loads(raw)
    require(h(rows) == GEOMETRY_PROJECTION)
    requests = {}
    for suffix, part in (("pilot", rows[:233]), ("volume", rows[233:])):
        guard()
        _, batch, _, manifest, supplement = d.offer(private_root, suffix)
        ids = sorted(r["handle"] for r in part if result[r["handle"]] == "preliminary")
        require(
            h(part)
            == {
                "pilot": "e13363844c8a71312a9d6602935f5d8f61d2a40b2ccc98f1ec164d4ea7786603",
                "volume": "a9d57f668f6705440001d8eb7c7f20051dfe1e18ce1129939ae8b19a79994d8a",
            }[suffix]
        )
        requests[suffix] = dict(
            schema="source-definition-positive/1",
            manifest=manifest,
            supplement=supplement,
            batch_id=batch,
            source_lm=ids,
            uses=[],
            training_authorization=False,
            release=False,
        )
    return requests


def foundation_request(private_root, guard, *, alpha=False):
    if alpha:
        from track_e import alpha_definitions84 as d
    else:
        from track_e import foundation_definitions as d

    selected = decisions(foundation=not alpha, alpha=alpha)
    rows = d.bind(private_root, guard)
    require(h(rows) == ("9aa671d50709ce12e571f2b9f2711561b77a094aa10ac346b6553377f62a724d" if alpha else FOUNDATION_PROJECTION))
    ids = sorted(r["handle"] for r in rows if selected[r["handle"]] == "preliminary")
    require(len(ids) == len(set(ids)) == (2 if alpha else 117))
    main, supplement = d.offer()
    return {("alpha" if alpha else "expansion"): dict(
        schema="source-definition-positive/1", manifest=main, supplement=supplement,
        batch_id=d.BATCH, source_lm=ids, uses=[], training_authorization=False, release=False,
    )}


def deliver(private_root, guard, *, geometry=False, foundation=False, alpha=False):
    from track_e import transport as t
    from .transfer import ADAPTER
    from pathlib import Path

    require(sha(Path(t.__file__)) == ADAPTER)
    require(sum((geometry, foundation, alpha)) <= 1)
    requests = foundation_request(private_root, guard, alpha=alpha) if foundation or alpha else (
        geometry_requests(private_root, guard)
        if geometry
        else prepare(private_root, guard)
    )
    local = private_root / "renew22"
    guard()
    require(not any((local / k).exists() for k in ("STOP", "REVOKED")))
    evidence, _ = t.verified_peer(local)
    require(t.confirm(local, evidence["reply"]) == evidence)
    target = t.private(
        Path(json.loads(t.read(local, "rendezvous.json", 4096))["shared"])
    )
    result = {}
    for suffix, obj in requests.items():
        guard()
        active()
        require(not any((target / k).exists() for k in ("STOP", "REVOKED")))
        raw = encode(obj)
        digest = h(obj)
        require(t.put(target, digest + ".json", raw) == digest)
        result[suffix] = dict(
            positive=len(obj["source_lm"]), bytes=len(raw), sha256=digest
        )
    return result
