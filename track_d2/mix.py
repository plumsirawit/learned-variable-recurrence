"""Deterministic stream with an index back to each exact private input row."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
from hashlib import sha256
import json
import time
import numpy as np

from .frontier import W, check, digest
from .encode import T
from .pack import EOS, BOS
from .corpus import sha
from .bpe import evidence

SIZE = 5120 * 98304
LEAN = {"source", "state", "leanlib"}
PASSES = {
    "kernel": 3,
    "subgoal": 3,
    "afp": 3,
    "hol": 3,
    "isabelle": 3,
    "code": 4,
    "code_extra": 4,
    **{k: 4 for k in LEAN},
}


def read(key, info):
    path = T / (key + ".bin")
    idx = T / (key + ".idx")
    if sha(path) != info["sha"] or sha(idx) != info["idx"]:
        raise ValueError("stream drift")
    return np.memmap(path, dtype="<u2", mode="r"), idx


def inventory():
    arrays = {}
    groups = defaultdict(list)
    excluded = defaultdict(Counter)
    seen = set()
    windows = set()
    for key, info in (evidence("library") | evidence("papers")).items():
        check()
        data, idx = read(key, info)
        arrays[key] = data
        cursor = 0
        kind = "papers" if key in evidence("rights")["shards"] else key
        with idx.open() as f:
            for row, line in enumerate(f):
                uid, off, count = line.split()
                off, n = int(off), int(count)
                cursor += n + 1
                raw = data[off : off + n]
                if off + n + 1 != cursor or data[cursor - 1] != EOS or raw.max() >= BOS:
                    raise ValueError("bad boundary")
                fingerprint = sha256(raw).digest()
                blocks = [sha256(raw[i : i + 2048]).digest() for i in range(0, n - 2047, 2048)]
                if (
                    fingerprint in seen
                    or len(set(blocks)) != len(blocks)
                    or any(b in windows for b in blocks)
                ):
                    excluded[kind].update(rows=1, content=n)
                    continue
                seen.add(fingerprint)
                windows.update(blocks)
                groups[kind].append((key, row, off, n + 1))
        if cursor != len(data) or cursor != info["positions"]:
            raise ValueError("trailing data")
    return arrays, groups, excluded, len(windows)


def ordered(items, seed):
    return sorted(items, key=lambda x: digest(f"{seed}/{x[0]}/{x[1]}"))


def build():
    start = time.monotonic()
    arrays, groups, excluded, blocks = inventory()
    if set(groups) != set(PASSES) | {"papers"}:
        raise ValueError("missing source")
    pool = {k: dict(docs=len(v), content=sum(x[-1] - 1 for x in v)) for k, v in groups.items()}
    papers = iter(ordered(groups["papers"], "29/papers"))
    # Four equal prediction quarters. One shuffle per source per active quarter.
    # At most one paper continues across a quarter boundary. Never cycle papers.
    carry = None
    quarters = []
    dest = W / "mixed.bin"
    idx = dest.with_suffix(".idx")
    cursor = 0
    totals = Counter()
    with dest.open("xb") as f, idx.open("x") as log:
        for stage in range(4):
            check()
            budget = SIZE + int(stage == 3)
            items = []
            for k, num in PASSES.items():
                if stage >= 4 - num:
                    items.extend(groups[k])
            budget -= sum(x[-1] for x in items)
            if budget <= 0:
                raise ValueError("no paper room")
            prefix = [carry] if carry else []
            if carry:
                budget -= carry[-1]
            while budget > 0:
                key, row, off, n = next(papers)
                if n > budget:
                    break
                items.append((key, row, off, n))
                budget -= n
            suffix = [(key, row, off, budget)] if budget else []
            carry = (key, row, off + budget, n - budget) if budget else None
            counts = Counter()
            for j, (key, row, off, n) in enumerate(prefix + ordered(items, f"29/{stage}") + suffix):
                if j % 10000 == 0:
                    check()
                raw = arrays[key][off : off + n]
                raw.tofile(f)
                print(stage, cursor, key, row, off, n, file=log)
                # First token of the entire stream is context only.
                length = n - int(cursor == 0)
                marker = int(raw[-1] == EOS)
                counts[key if key in PASSES else "papers"] += length - marker
                counts["eos"] += marker
                cursor += n
            if sum(counts.values()) != SIZE - int(stage == 0) + int(stage == 3):
                raise ValueError("quarter length")
            quarters.append(counts)
            totals.update(counts)
    if cursor != 4 * SIZE + 1 or sum(totals.values()) != 4 * SIZE:
        raise ValueError("cursor")
    print(
        json.dumps(
            dict(
                pool=pool,
                excluded=excluded,
                blocks=blocks,
                quarters=quarters,
                predictions=totals,
                sha=sha(dest),
                idx=sha(idx),
                seconds=time.monotonic() - start,
            )
        )
    )


if __name__ == "__main__":
    build()
