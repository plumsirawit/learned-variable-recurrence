"""Validate a frozen candidate-only sidecar. No benchmark or student interface."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import zlib

SINGLE = "handle binding family surface structural name_hash source_review environment".split()
SETS = "windows subtrees dependencies".split()
ROLES = ("context_only", "proof_supervision")


def check(ok):
    if not ok:
        raise ValueError("invalid digest delivery")


def encode(obj):
    return json.dumps(
        obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    ).encode()


def parse(data):
    obj = json.loads(data)
    check(type(obj) is dict and encode(obj) == data)
    return obj


def digest(s):
    return type(s) is str and re.fullmatch("[0-9a-f]{64}", s) is not None


def pin(raw):
    return sha256(raw).hexdigest()


def validate(m, raw):
    check(
        set(m)
        == set(
            "batch_id distinct_structural files kind producer_commit projection_sha256 roles schema screening_only source_revisions staging_sha256 training_authorization uses".split()
        )
    )
    check(m["schema"] == "zahedi-screen/2" and m["kind"] == "digest_only")
    check(m["screening_only"] is True and m["training_authorization"] is False and m["uses"] == [])
    check(re.fullmatch("[a-z0-9-]+", m["batch_id"]))
    check(digest(m["projection_sha256"]) and digest(m["staging_sha256"]))
    check(
        m["source_revisions"]
        and all(
            re.fullmatch("[0-9a-f]{40}", x)
            for x in [m["producer_commit"], *m["source_revisions"].values()]
        )
    )
    check(
        set(m["roles"]) <= set(ROLES)
        and all(type(n) is int and n >= 0 for n in m["roles"].values())
    )
    check(type(m["distinct_structural"]) is int)
    (f,) = m["files"]
    check(set(f) == set("bytes path rows sha256 uncompressed_bytes uncompressed_sha256".split()))
    check(all(type(f[k]) is int and f[k] > 0 for k in ("bytes", "rows", "uncompressed_bytes")))
    check(f["path"] == "screen.jsonl.gz" and f["sha256"] == pin(raw) and f["bytes"] == len(raw))
    check(f["uncompressed_bytes"] <= 512 * 1024**2)
    stream = zlib.decompressobj(31)
    data = stream.decompress(raw, f["uncompressed_bytes"] + 1)
    check(stream.eof and not stream.unused_data and len(data) == f["uncompressed_bytes"])
    check(pin(data) == f["uncompressed_sha256"] and data.endswith(b"\n"))
    rows = []
    by_type = {}
    by_family = {}
    proofs = set()
    prev = ""
    for line in data[:-1].split(b"\n"):
        r = parse(line)
        check(set(r) == set([*SINGLE, *SETS, "role", "origins"]))
        check(all(digest(r[x]) for x in SINGLE) and r["role"] in ROLES)
        for k in SETS + ["origins"]:
            a = r[k]
            check(type(a) is list and all(digest(x) for x in a))
            if k == "origins":
                check(len(a) == 2 and a[0] != a[1])
            else:
                check(sorted(set(a)) == a and (k != "windows" or a))
        check(prev < r["handle"])
        prev = r["handle"]
        t, g = r["structural"], r["family"]
        check(by_type.setdefault(t, g) == g and by_family.setdefault(g, t) == t)
        if r["role"] == "proof_supervision":
            proofs.add(t)
        rows.append(r)
    check(len(rows) == f["rows"] and len(proofs) == len(by_type) == m["distinct_structural"])
    check(Counter(r["role"] for r in rows) == Counter(m["roles"]))
    for k in ("binding", "name_hash"):
        check(len(set(r[k] for r in rows)) == len(rows))
    return rows


def receive(folder, expected):
    check(
        digest(expected)
        and folder.resolve() == folder
        and {p.name for p in folder.iterdir()} == {"manifest.json", "screen.jsonl.gz"}
    )
    for p in (folder, *folder.iterdir()):
        check(
            not p.is_symlink() and p.stat().st_uid == os.getuid() and p.stat().st_mode & 0o077 == 0
        )
    raw = (folder / "manifest.json").read_bytes()
    check(pin(raw) == expected)
    m = parse(raw.removesuffix(b"\n"))
    rows = validate(m, (folder / "screen.jsonl.gz").read_bytes())
    return {
        "manifest": expected,
        "source_revisions": m["source_revisions"],
        "producer": m["producer_commit"],
        "loader": pin(Path(__file__).read_bytes()),
        "roles": m["roles"],
        "members": len(rows),
        "structural": m["distinct_structural"],
        "surface": len(set(x["surface"] for x in rows)),
        "binding": pin(encode([[r["handle"], r["binding"], r["family"], r["role"]] for r in rows])),
        "uses": [],
        "screened": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("published_manifest")
    a = parser.parse_args()
    print(encode(receive(a.folder, a.published_manifest)).decode())
