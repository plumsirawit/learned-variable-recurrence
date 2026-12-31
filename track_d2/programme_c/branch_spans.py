"""Count potential nested control-flow exposure. No assumptions about action success."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
import sys
import time
from . import span_census as s
from .span_census import (
    require,
    private,
    check,
    WORK,
    REPORTS,
    immutable,
    reserve,
    digest,
)

PARENT = "b91c806e616f241bf2f2b69f8fcd356aec50da1d01697b2d9786def248962f34"
SOURCE = Path(__file__).with_name("BranchSpans.lean")
PIN = "387e12da6ad8df36b9d70348f6c1d03f941ba0eff607b145307f9a2a4c63c8b2"
WORDS = {"first", "try", "repeat", "fail_if_success"}


def parse(proc, raw):
    proc.stdin.write(json.dumps(raw.decode(), ensure_ascii=False).encode() + b"\n")
    proc.stdin.flush()
    matches = json.loads(proc.stdout.readline())
    for lo, hi, word in matches:
        require(
            word in WORDS
            and 0 <= lo < hi <= len(raw)
            and raw[lo:hi].startswith(word.encode())
        )
    return matches


def fixture(proc):
    src = b"example : True := by\n  try fail\n  fail_if_success exact 0\n  repeat skip\n  first | exact 0 | trivial\n"
    require({w for _, _, w in parse(proc, src)} == WORDS)
    require(not parse(proc, b"example (first : True) : True := by exact first\n"))


def scan(proc, block, tree):
    stats = Counter()
    for blob, trace, rows in block["rows"]:
        if not rows:
            continue
        check()
        raw = s.f.git(s.f.SOURCE, "cat-file", "blob", tree[blob])
        require(sha256(raw).hexdigest() == blob)
        matches = parse(proc, raw) if any(w.encode() in raw for w in WORDS) else []
        parents = set()
        for i, lo, hi, n, v, end, o, e in rows:
            require(lo <= n < v < o < e <= end <= hi)
            stats["actions"] += 1
            words = {w for a, b, w in matches if v <= a < o < e <= b <= end}
            if words:
                stats["inside"] += 1
                stats.update(words)
                parents.add((lo, hi))
                if raw[o:e] == b"fail":
                    stats["nested_literal_fail"] += 1
            if any((o, e) == (a, b) for a, b, _ in matches):
                stats["whole_control"] += 1
        stats["parents_with_nested"] += len(parents)
    return stats


def run():
    stop = time.monotonic() + 330
    s.room(8 << 20)
    receipt = REPORTS / "programme_c/parent_spans1.json"
    require(s.f.sha(receipt) == PARENT and s.f.sha(SOURCE) == PIN)
    parent = json.loads(receipt.read_bytes())
    require(parent["finished"] and not parent["uses"])
    root = private(WORK / ("parents-" + parent["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == parent["commitment"])
    tree = {h: oid for oid, h, _ in s.d.inventory().values()}
    engine = digest([PARENT, PIN, s.f.sha(Path(__file__)), s.d.SOURCE])
    folder = WORK / ("branches-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(SOURCE)
    total = Counter()
    chunks = []
    complete = 0
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE) as proc:
        try:
            fixture(proc)
            for i, h in enumerate(hashes):
                check()
                if time.monotonic() >= stop:
                    break
                block = json.loads(private(root / h).read_bytes())
                require(digest(block) == h and not block["uses"])
                cursor = folder / str(i)
                if cursor.exists():
                    key = private(cursor).read_text()
                    require(
                        len(key) == 64 and all(c in "0123456789abcdef" for c in key)
                    )
                    row = json.loads(private(folder / key).read_bytes())
                else:
                    row = dict(
                        engine=engine, parent=h, stats=scan(proc, block, tree), uses=[]
                    )
                    key = digest(row)
                    immutable(folder / key, s.encode(row))
                    immutable(cursor, key.encode())
                require(
                    digest(row) == key
                    and row["engine"] == engine
                    and row["parent"] == h
                    and not row["uses"]
                )
                require(
                    row["stats"].get("actions", 0) == block["counts"].get("agree", 0)
                )
                total.update(row["stats"])
                chunks.append(key)
                complete += block["counts"]["modules"]
                print("verified", complete, flush=True)
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    check()
    if complete == 8743:
        require(total["actions"] == 266040)
    return dict(
        complete=complete,
        finished=complete == 8743,
        engine=engine,
        commitment=digest(chunks),
        counts=total,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = REPORTS / "programme_c" / ("branch_spans" + label + ".json")
    require(not target.exists())
    with reserve("pc_branchspans", 400, 2):
        check(400)
        immutable(target, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
