"""Reproduce the current D2 + E candidate. Positive declarations only. CPU only."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic

import numpy as np
from tokenizers import Tokenizer
from . import shards, screened_verify
from .shards import require
from .corpus import sha
from .custody_run import ROOT, OUT, active, private, runtime
from .f2_data import formal
from .f2_pack import packed_batch

E_PIN = "92013a70cbbb1c3ea80d2a7bb154788c7f7d8e23b33f7962c15911d7fcabbdc3"
E_REV = "5d8e4f7ed43c72b5158f07b6cc19c81951056a8dbf7e4ca623cd001f7fd46140"
E_LINEAGE = "88e1d9cc4ad0acea1b5c21c8e5debd6dc382b99c63ebe00a7e2254ae22012372"
E = ROOT.parent / "lvr-e-private"
BASE = OUT / "screened_a"
ROLES = ["source", "whole", "segment"]


def guard():
    active()
    for p in (BASE, E, E / "admit_b", E / "admit_c"):
        require(not any((p / k).exists() for k in ("STOP", "REVOKED")))
    lineage = ROOT.parent / "lvr-track-e/reports/track_e/lineage.json"
    graph = json.loads(lineage.read_bytes())
    require(sha256(shards.encode(graph["original_proof_01"])).hexdigest() == E_LINEAGE)
    require(E_PIN not in graph.get("revoked", []))


def verified():
    guard()
    runtime()
    _, m = screened_verify.confirm(BASE)
    for folder in (E / "admit_b", E / "admit_c"):
        receipt = private(folder / "manifest.json")
        require(sha(receipt) == E_PIN)
        e = json.loads(receipt.read_bytes())
        require(
            e["review"] == "GREEN" and e["uses"] == ["proof_supervision"] and e["teacher"] is None
        )
        require(not e["training"] and not e["release"] and e["vocab_measurement"] == m["tokenizer"])
        for k, pin in e["files"].items():
            require(sha(private(folder / k)) == pin)
    return m, e


def valid(row, i):
    k, uid, x, y = row
    require(k in (["whole"] if i else ROLES) and sha256((x + y).encode()).hexdigest() == uid)
    for text in [x, y] if k != "source" else [x]:
        # Only the pinned, replayed original E offer has operator exceptions.
        require(formal(re.sub(r"<\||\|>", "f", text) if i else text))
    require(bool(y) == (k != "source"))


def stream(path, i, tok, controls, offset):
    with path.open("rb") as f:
        f.seek(offset)
        while True:
            rows = []
            start = f.tell()
            while len(rows) < 1024 and f.tell() - start < 2**20:
                line = f.readline(262145)
                if not line:
                    break
                require(line.endswith(b"\n") and len(line) <= 262144)
                row = json.loads(line)
                valid(row, i)
                rows.append(row)
            if not rows:
                break
            packed = []
            for k, uid, ids, left, right in packed_batch(tok, controls, rows):
                require(len(ids) <= 4097)
                key = bytes.fromhex(uid)
                if k == "segment":
                    key = sha256(key + left.to_bytes(4, "little")).digest()
                packed.append(
                    (k, key, np.asarray(ids, dtype="<u2").tobytes(), left + 2 if right else 0)
                )
            yield f.tell(), packed


def verify_read(root, pin, m):
    controls = m["config"]["controls"]
    totals = {}
    for role in ROLES:
        counts = Counter()
        for rank in range(3):
            guard()
            for cursor, raw, start in shards.read(root, pin, role, rank, 3):
                ids = np.frombuffer(raw, dtype="<u2")
                require(ids[-1] == controls["eos"])
                if start:
                    require(ids[0] == controls[role] and ids[start - 1] == controls["response"])
                    require(start < len(ids) - 1 and start > 2)
                    counts["answer"] += len(ids) - 1 - start
                counts.update(
                    records=1, positions=len(ids), labels=len(ids) - start if start else 0
                )
        for key in ["records", "positions", "labels"]:
            require(counts[key] == sum(r.get(role, {}).get(key, 0) for r in m["totals"]))
        totals[role] = counts
    return totals


def build(label):
    require(label in ("scale_c", "scale_d"))
    m, e = verified()
    tok = Tokenizer.from_file(str(BASE / "tokenizer.json"))
    paths = [BASE / "direct.jsonl", E / "admit_b/direct.jsonl"]

    def blocks(i, pos):
        yield from stream(paths[i], i, tok, m["controls"], pos)
        require(sha(paths[i]) == [m["records"], e["files"]["direct.jsonl"]][i])

    config = dict(
        roles=ROLES,
        tokenizer=m["tokenizer"],
        controls=m["controls"],
        format="formal-f2-v1",
        loader=sha(Path(shards.__file__)),
        builder=sha(Path(__file__)),
        training=False,
        release=False,
    )
    parents = [screened_verify.CURRENT, E_PIN]
    root = ROOT / label
    start = monotonic()
    if label == "scale_c":
        first, _ = shards.append(root, config, parents[:1], blocks, guard)
        print("base", first, flush=True)
    pin, doc = shards.append(root, config, parents, blocks, guard)
    t = monotonic()
    check = verify_read(root, pin, doc)
    print(
        json.dumps(
            dict(
                pin=pin,
                loader=config["loader"],
                builder=config["builder"],
                chunks=len(doc["chunks"]),
                parents=parents,
                totals=doc["totals"],
                check=check,
                elapsed=t - start,
                read=monotonic() - t,
            )
        )
    )


if __name__ == "__main__":
    os.umask(0o077)
    build(sys.argv[1])
