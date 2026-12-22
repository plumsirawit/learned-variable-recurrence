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


def decisions():
    active()
    root = private(Z / "work" / "definition74_result")
    receipt = private(root / "receipt.json")
    require(sha(receipt) == RECEIPT)
    info = json.loads(receipt.read_bytes())
    src = private(Z / "accepted" / "definition74.json")
    require(
        info["candidate"] == sha(src) == PROJECTION and info["audit_families"] == 213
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
        and Counter(result.values()) == {"preliminary": 213, "hold": 9}
    )
    active()
    immutable(Z / "accepted" / "definition74-dispositions.json", encode(result))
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


def deliver(private_root, guard):
    from track_e import transport as t
    from .transfer import ADAPTER
    from pathlib import Path

    require(sha(Path(t.__file__)) == ADAPTER)
    requests = prepare(private_root, guard)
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
