"""Offline answer-free roster preflight. Never narrows the active comparison index."""

from hashlib import sha1, sha256
import json
import re

REV = "0c200c9b54fe785fbaeea52be8f47c60245788bc"
SIZES = {"locked": 4680, "unused": 516, "inventory": 2041}


def require(ok):
    if not ok:
        raise ValueError("roster rejected")


def split(path):
    return int(sha1(path.encode()).hexdigest(), 16) % 100


def rank(path):
    return sha256(("C21" + path).encode()).digest()


def verify(raw, expected, tree, assigned):
    """expected must be independently pinned from prior roster provenance.

    tree comes from ls-tree of REV. assigned is the positive training frontier.
    The allowed digest field commits a qualified theorem identifier, never text.
    """
    require(0 < len(raw) < 8 << 20 and sha256(raw).hexdigest() == expected)
    try:
        doc = json.loads(raw)
    except (ValueError, UnicodeError):
        raise ValueError("roster encoding") from None
    require(
        json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"
        == raw
    )
    require(type(doc) is dict and set(doc) == {"revision", "inventory_job", *SIZES})
    require(doc["revision"] == REV and doc["inventory_job"] == 25320323)
    require(len(tree) == 8743 and len(assigned) == 3760 and set(assigned) <= tree.keys())
    for channel, count in SIZES.items():
        rows = doc[channel]
        require(type(rows) is list and len(rows) == count)
        seen = set()
        for row in rows:
            is_file = channel == "inventory"
            require(type(row) is list and len(row) == (2 if is_file else 3))
            p, blob = row[:2]
            require(type(p) is str and p in tree and tree[p] == blob and p.startswith("Mathlib/"))
            idx = split(p)
            if is_file:
                require(idx < 90 and p not in seen)
                seen.add(p)
            else:
                require(
                    (idx >= 95 if channel == "locked" else 90 <= idx < 95) and p not in assigned
                )
                key = row[2]
                require(type(key) is str and re.fullmatch("[a-f0-9]{64}", key) and key not in seen)
                seen.add(key)
    paths = [p for p, _ in doc["inventory"]]
    require(paths == sorted(paths, key=rank) and not set(paths[1540:]).intersection(assigned))
    return dict(locked=4680, unused=516, reserve=501, narrowed=False)
