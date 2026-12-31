"""Independently bind closed symbolic attempts to positive source and answer bytes."""

from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import time

from tokenizers import Tokenizer
from . import production as q
from .f2_data import formal
from .shards import require

OUT = q.HOME / "audit"
SPEC = "e6380248d14d88ca89fe6d3afe1fe398e2bb549f26eba9ac9eafb2e006775d58"


def candidate(uid, record, item, tok):
    raw, status, checksum = record
    obj = json.loads(raw)
    require(q.digest(raw) == checksum and obj["parent"] == uid and q.disposition(obj) == status)
    if status != "verified_alternative":
        return None
    lines, row = item
    ref = obj["reference"]
    win = obj["attempts"][-1]
    require(ref["action"] is None and win["action"] in q.SAFE)
    for trial in (ref, win):
        for new, check in enumerate(trial["checks"]):
            text, name = q.isolated.prefix(lines, row, trial["action"], bool(new), preserve=True)
            require(q.digest(text + "#check " + name + "\n") == check["source"])
    body = " by " + win["action"]
    require(formal(body) and formal(row["head"]))
    ids = tok.encode(body, add_special_tokens=False).ids
    require(tok.decode(ids, skip_special_tokens=False) == body)
    distinct = row["body"].split() != body.split()
    return dict(
        parent=uid,
        action=q.SAFE.index(win["action"]),
        proof=q.digest(row["head"] + body),
        distinct=distinct,
        answer_positions=len(ids),
        receipt=checksum,
    )


def publish(path, data):
    if not path.exists():
        q.atomic(path, data)
    require(json.loads(q.private(path).read_bytes()) == data)
    return q.sha(path)


def run():
    os.umask(0o077)
    q.guard()
    require(len(os.sched_getaffinity(0)) == 1 and os.environ.get("CUDA_VISIBLE_DEVICES") == "")
    OUT.mkdir(exist_ok=True)
    q.private(OUT)
    lock = (OUT / "audit.lock").open("ab")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    jobs, order, spec = q.inventory()
    spec["inherited"] = q.FIRST
    require(q.stamp(spec) == SPEC)
    db = sqlite3.connect(q.private(q.HOME / "continued.sqlite").as_uri() + "?mode=ro", uri=True)
    require(json.loads(db.execute("select spec from run").fetchone()[0]) == spec)
    path = q.OUT / "screened_a/tokenizer.json"
    tok = Tokenizer.from_file(str(path))
    manifest = dict(
        parent=SPEC,
        rights=spec["rights"],
        tokenizer=q.sha(path),
        code=q.sha(Path(__file__)),
        teacher=None,
        student_uses=[],
        release=False,
    )
    parts = []
    counts = Counter()
    for start in range(0, len(order), q.CHUNK):
        batch = order[start : start + q.CHUNK]
        marks = ",".join("?" for _ in batch)
        while True:
            q.guard()
            rows = {
                u: r
                for u, *r in db.execute("select * from done where uid in (" + marks + ")", batch)
            }
            if len(rows) == len(batch):
                break
            if time.time() - (q.HOME / "status.json").stat().st_mtime > 420:
                raise RuntimeError("producer stalled")
            time.sleep(10)
        result = []
        for u in batch:
            row = candidate(u, rows[u], jobs[u], tok)
            if row:
                result.append(row)
                counts.update(
                    paired=1,
                    distinct=int(row["distinct"]),
                    answer_positions=row["answer_positions"] * int(row["distinct"]),
                )
        part = dict(
            manifest, start=start, inputs=q.stamp([rows[u][-1] for u in batch]), candidates=result
        )
        parts.append(publish(OUT / f"part-{start:04}.json", part))
        q.atomic(
            OUT / "status.json",
            dict(
                manifest,
                parts=len(parts),
                checked=start + len(batch),
                counts=counts,
                updated=time.time(),
            ),
        )
    publish(OUT / "receipt.json", dict(manifest, parts=parts, counts=counts))


if __name__ == "__main__":
    run()
