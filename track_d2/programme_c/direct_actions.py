"""Find literal whole-value actions for a future replay diagnostic. No execution."""

from bisect import bisect_left
from collections import Counter
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import sys
import tarfile

from . import span_census as s
from .branch_spans import PARENT
from .span_census import (
    check,
    digest,
    immutable,
    private,
    require,
    reserve,
    WORK,
    REPORTS,
)


def offsets(raw, actions):
    lines = raw.decode().split("\n")
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line.encode()) + 1)
    result = []
    for row in actions:
        index, col = row["line"] - 1, row["col"]
        if not (0 <= index < len(lines) and 0 <= col < len(lines[index])):
            return None
        result.append(starts[index] + len(lines[index][:col].encode()))
    return result


def scan(raw, actions, rows, stats):
    result = []
    positions = offsets(raw, actions)
    ordered = sorted(positions or [])
    for i, lo, hi, n, v, end, o, e in rows:
        row = actions[i]
        require(lo <= n < v < o < e <= end <= hi and raw[o:e] == row["tactic"].encode())
        stats["actions"] += 1
        if e != end or raw[v : v + 2] != b":=" or raw[v + 2 : o].strip() != b"by":
            continue
        stats["whole"] += 1
        if positions is None or positions[i] != o:
            stats["coordinate_hold"] += 1
            continue
        if bisect_left(ordered, end) - bisect_left(ordered, v) != 1:
            stats["multiple_starts"] += 1
            continue
        stats["sole_start"] += 1
        if s.f.clean(row["tactic"]) != row["tactic"]:
            stats["cleaning_changes"] += 1
            continue
        result.append(i)
    return result


def run():
    s.room(8 << 20)
    receipt = REPORTS / "programme_c/parent_spans1.json"
    require(s.f.sha(receipt) == PARENT)
    parent = json.loads(receipt.read_bytes())
    require(parent["finished"] and not parent["uses"])
    root = private(WORK / ("parents-" + parent["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == parent["commitment"])
    data, sums = s.d.archive()
    hashes_by_name = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    lookup = {}
    for path, (oid, blob, _) in s.d.inventory().items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        key = (blob, hashes_by_name[member])
        require(key not in lookup)
        lookup[key] = path, member, oid
    stats = Counter()
    picks = []
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for h in hashes:
            check()
            block = json.loads(private(root / h).read_bytes())
            require(digest(block) == h and not block["uses"])
            for blob, trace, rows in block["rows"]:
                if not rows:
                    continue
                check()
                path, member, oid = lookup.pop((blob, trace))
                packed = tar.extractfile(member).read()
                require(sha256(packed).hexdigest() == trace)
                doc = json.loads(gzip.decompress(packed))
                require(doc["file"] == path and not doc["errors"])
                raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
                require(sha256(raw).hexdigest() == blob)
                ids = scan(raw, doc["tactics"], rows, stats)
                if ids:
                    stats["unchanged"] += len(ids)
                    i = min(ids, key=lambda j: digest(["direct-action-v1", trace, j]))
                    picks.append([digest(["direct-module-v1", path]), blob, trace, i])
    require(stats["actions"] == 266040 and len(picks) >= 16)
    selection = sorted(picks)[:16]
    key = digest(selection)
    target = WORK / ("direct-" + key)
    if not target.exists():
        immutable(target, s.encode(selection))
    require(private(target).read_bytes() == s.encode(selection))
    check()
    return dict(
        parent=PARENT,
        implementation=s.f.sha(Path(__file__)),
        archive=s.d.ARCHIVE,
        modules=len(picks),
        sample=len(selection),
        commitment=key,
        counts=stats,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("direct_actions" + label + ".json")
    require(not dest.exists())
    with reserve("pc_directactions", 155, 2):
        check(155)
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
