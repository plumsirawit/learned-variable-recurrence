"""Offline readback of the internal delivery. No access to the original storage."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile
from tokenizers import Tokenizer


def require(ok):
    if not ok:
        raise ValueError("internal batch mismatch")


def digest(raw):
    return sha256(raw).hexdigest()


def readback(manifest, archive, batch, expected, check):
    check()
    require(digest(manifest) == expected)
    m = json.loads(manifest)
    require(m["schema"] == "fm-delivery/v1" and m["batch_id"] == batch)
    require(
        m["files"]
        == [dict(path="internal.zip", sha256=digest(archive), bytes=len(archive))]
    )
    summary = m["summary"]
    roles = ("source", "whole", "segment")
    names = {"lineage.json", "tokenizer.json", *(k + ".jsonl" for k in roles)}
    require(summary["scope"] == "internal-local-staging-only")
    data = {}
    with ZipFile(BytesIO(archive)) as z:
        require(z.namelist() == sorted(names) == [v["path"] for v in m["members"]])
        for v in m["members"]:
            name = v["path"]
            require(z.getinfo(name).file_size == v["bytes"] <= 64 << 20)
            data[name] = z.read(name)
            require(digest(data[name]) == v["sha256"])
    info = json.loads(data["lineage.json"])
    require(info["summary"] == summary and info["schema"] == "internal-formal-roles/v1")
    for doc in (info, m):
        require(
            doc["uses"] == [] and doc["training"] is False and doc["release"] is False
        )
    require(digest(data["tokenizer.json"]) == summary["tokenizer"])
    tokenizer = Tokenizer.from_str(data["tokenizer.json"].decode())
    controls = info["controls"]
    require(len(set(controls.values())) == len(controls) == 4)
    parents = info["parents"]
    require([p["index"] for p in parents] == list(range(len(parents))))
    counts = {}
    for role in roles:
        last = -1
        seen = set()
        distribution = Counter()
        stats = Counter()
        for n, line in enumerate(data[role + ".jsonl"].splitlines()):
            if n % 512 == 0:
                check()
            i, k, uid, x, y = json.loads(line)
            require(type(i) is int and 0 <= i < len(parents) and i >= last)
            last = i
            require(role == k and digest((x + y).encode()) == uid)
            require(x and bool(y) == (k != "source"))
            a, b = [tokenizer.encode(t).ids for t in (x, y)]
            require(tokenizer.decode(a) == x and tokenizer.decode(b) == y)
            key = (uid, len(a) if k == "segment" else 0)
            require(key not in seen)
            seen.add(key)
            distribution[i] += 1
            size = len(a) + len(b) + (3 if b else 1)
            require(size <= 4097 and not set(controls.values()).intersection(a + b))
            stats.update(records=1, positions=size, labels=len(b) + 1 if b else 0)
            if b:
                stats["answer"] += len(b)
        require(
            all(
                distribution[i] == p["records"].get(role, 0)
                for i, p in enumerate(parents)
            )
        )
        counts[role] = dict(stats)
    require(counts == summary["counts"])
    require(
        counts["source"]["positions"] - counts["source"]["records"]
        == summary["dense_content"]
    )
    check()
    return counts
