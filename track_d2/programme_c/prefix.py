"""Metadata-only feasibility check. No data reader, grant or active index change."""
from hashlib import sha256
import json
import re
from ..custody.roster_check import rank, split, REV, require

C21 = "79a74d42901e4487e4dabb22fd5002dfa155deeeb78b60eb0d4a3866cb2e9189"
C19 = "c89870e322bf2e2d313b2ff941bc896a9a0b2bfd999a9354990a0eec60d440f7"


def rows(raw, expected, size, tree, order, minimum):
    require(0 < len(raw) < 8 << 20 and sha256(raw).hexdigest() == expected)
    data = json.loads(raw)
    require(type(data) is list and len(data) == size)
    paths = []
    for row in data:
        require(type(row) is list and len(row)==3)
        path, count, source = row
        require(type(path) is str and path in tree and split(path)<90)
        require(type(count) is int and minimum <= count <= 7)
        require(type(source) is str and re.fullmatch("[0-9a-f]{64}",source))
        paths.append(path)
    require(len(set(paths))==size and paths==sorted(paths,key=order))
    return paths


def upper(train, assigned, collected, excluded):
    # The original inventory was sorted by this same key. All reserved rows
    # occur strictly after the collection prefix. C19 did not enter the inventory.
    boundary = rank(collected[-1])
    prefix = {p for p in train if rank(p) < boundary}
    return len((prefix | set(collected) | set(excluded)) - set(assigned))


def preflight(revision, tree, assigned, c21, c19=None):
    """Custody only. tree is trusted ls-tree metadata, assigned the pinned trace mapping."""
    require(revision == REV and len(tree)==8743 and len(assigned)==3760)
    require(all(p.startswith("Mathlib/") and p.endswith(".lean") for p in tree))
    require(all(p in tree and tree[p]==oid and split(p)<90 for p,oid in assigned.items()))
    train = {p for p in tree if split(p)<90}
    collected = rows(c21,C21,1540,tree,rank,1)
    excluded = [] if c19 is None else rows(
        c19,C19,1028,tree,lambda p:sha256(("C19"+p).encode()).digest(),4)
    require(not set(excluded).intersection(collected))
    return dict(extra_paths_before_checks=upper(train,assigned,collected,excluded),
                admitted=0, narrowed=False)
