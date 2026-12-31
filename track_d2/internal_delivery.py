"""Rebuild only the admitted role views locally. No source archives or custody logs."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

from . import (
    h9_next_register as register,
    h9_next_pack as nxt,
    scale_store as s,
    shards,
)
from .cpu_budget import reserve
from .delivery import package, json_bytes
from .native87 import guard, PRIVATE, sha
from .shards import require
from track_e import transport as t
from track_e.digest_offer import pin

REGISTER = "f4d08802e2c1afc848c3c8a3e650bd38c3875738590ebb11d975dbb26bffab4d"


def sources(meta, offers):
    files = [(s.BASE, meta["records"], s.screened_verify.CURRENT)]
    files.extend(
        (s.paths(k)[0], v["files"]["direct.jsonl"], s.OFFERS[k]["pin"])
        for k, v in offers.items()
    )
    for i, (root, digest, parent) in enumerate(files):
        guard()
        raw = s.private(root / "direct.jsonl").read_bytes()
        require(pin(raw) == digest)
        rows = list(map(json.loads, raw.splitlines()))
        for row in rows:
            s.valid(row, i)
        yield parent, rows
    for script, rows in [
        (nxt.previous, list(nxt.previous.role_rows())),
        (nxt, list(nxt.role_rows("1"))),
    ]:
        guard()
        yield pin(
            nxt.encode(
                [script.RECEIPT, sha(Path(script.__file__)), pin(nxt.encode(rows))]
            )
        ), rows


def build():
    guard()
    receipt = (register.OUT / "h9_next_candidate.json").read_bytes()
    require(pin(receipt) == REGISTER)
    approved = json.loads(receipt)
    require(
        register.audit() == approved
        and not approved["training"]
        and not approved["release"]
    )
    snapshot = approved["snapshot"]
    root = t.private(PRIVATE / "h9-next-shadow-1")
    raw = t.read(root, snapshot)
    require(
        pin(raw) == snapshot and raw == t.read(PRIVATE / "h9-next-shadow-3", snapshot)
    )
    doc = json.loads(raw)
    meta, offers = s.verified()
    vocab = t.read(s.BASE, "tokenizer.json")
    require(
        pin(vocab)
        == approved["tokenizer"]
        == meta["tokenizer"]
        == doc["config"]["tokenizer"]
    )
    tok = s.Tokenizer.from_str(vocab.decode())
    controls = meta["controls"]
    require(doc["config"]["separate_views"] and controls == doc["config"]["controls"])
    require(set(s.ROLES) == set(approved["counts"]) == {"source", "whole", "segment"})
    streams = {k: iter(shards.read(root, snapshot, k)) for k in s.ROLES}
    seen = {k: set() for k in s.ROLES}
    counts = {k: Counter() for k in s.ROLES}
    buffers = {k: bytearray() for k in s.ROLES}
    lineage = []
    for i, ((parent, rows), expected) in enumerate(
        zip(sources(meta, offers), doc["parents"], strict=True)
    ):
        require(parent == expected)
        added = Counter()
        for j in range(0, len(rows), 512):
            guard()
            batch = rows[j : j + 512]
            for row, (k, uid, ids, left, right) in zip(
                batch, s.packed_batch(tok, controls, batch), strict=True
            ):
                key = bytes.fromhex(uid)
                if k == "segment":
                    key = sha256(key + left.to_bytes(4, "little")).digest()
                if key in seen[k]:
                    continue
                seen[k].add(key)
                _, packed, start = next(streams[k])
                require(
                    packed == s.np.asarray(ids, dtype="<u2").tobytes()
                    and start == (left + 2 if right else 0)
                )
                require(pin((row[2] + row[3]).encode()) == uid and len(ids) <= 4097)
                buffers[k].extend(shards.encode([i, *row]) + b"\n")
                counts[k].update(
                    records=1, positions=len(ids), labels=right + 1 if right else 0
                )
                if right:
                    counts[k]["answer"] += right
                added[k] += 1
        for k in s.ROLES:
            require(added[k] == doc["totals"][i].get(k, {}).get("records", 0))
        lineage.append(dict(index=i, parent_sha256=parent, records=added))
    require(all(next(stream, None) is None for stream in streams.values()))
    require(counts == approved["counts"])
    dense = counts["source"]["positions"] - counts["source"]["records"]
    require(dense == 4918067 and counts["whole"]["records"] == 31633)
    summary = dict(
        scope="internal-local-staging-only",
        snapshot=snapshot,
        counts=counts,
        dense_content=dense,
        tokenizer=pin(vocab),
        new_admissions=0,
        redistribution_cleared=0,
    )
    view = dict(
        schema="internal-formal-roles/v1",
        summary=summary,
        parents=lineage,
        fields=["parent_index", "role", "content_sha256", "input_lean", "target_lean"],
        controls={k: controls[k] for k in ("eos", "response", "whole", "segment")},
        register_sha256=REGISTER,
        packer_sha256=sha(Path(__file__)),
        pending=["source-notice mapping", "dependency and attribution review"],
        training=False,
        release=False,
        uses=[],
    )
    entries = {k + ".jsonl": bytes(data) for k, data in buffers.items()}
    entries.update({"tokenizer.json": vocab, "lineage.json": json_bytes(view)})
    s.guard()
    return entries, summary


if __name__ == "__main__":
    (batch,) = sys.argv[1:]
    require(batch.startswith("FM01-Z-INTERNAL-"))
    with reserve("eo_internalstage", 180, 1):
        package(batch, "internal.zip", *build())
