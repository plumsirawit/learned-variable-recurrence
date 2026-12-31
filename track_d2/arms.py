"""Build common-order 2048+1 LM blocks for owner review. No optimizer or scoring."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
import json

import numpy as np

from .acquire import X
from .bpe import evidence
from .corpus import sha
from .frontier import check, digest, W
from .pack import EOS

# Slots are 1% of all prediction positions. Number shared replacements last.
BASE = ["source", "state", "leanlib"]
OTHER = ["books"] * 7 + ["code"] * 3 + ["code_extra"] * 4 + ["afp"] * 12 + ["isabelle"] * 2 + ["hol"]
LEAN = ["state"] * 2 + ["kernel"] * 2 + ["subgoal"] * 3
EXTRA = ["source"] * 2 + ["state"] * 8 + ["leanlib"] * 2 + ["kernel"] * 2 + ["subgoal"] * 6
ARMS = {
    "A": BASE + ["papers"] * 97,
    "B": BASE + ["papers"] * 41 + OTHER + LEAN + ["papers"] * 20,
    "C": BASE + ["papers"] * 41 + OTHER + LEAN + EXTRA,
}
WIDTH = 2048
ROWS = 480
OUT = W / "matched"


def inputs():
    spec = evidence("mix")
    path = W / "mixed.bin"
    if sha(path) != spec["sha"] or sha(path.with_suffix(".idx")) != spec["idx"]:
        raise ValueError("parent")
    data = np.memmap(path, dtype="<u2", mode="r")
    need = {k: n * ROWS * WIDTH + 1 for k, n in Counter(ARMS["C"]).items()}
    need["papers"] = 97 * ROWS * WIDTH + 1
    streams = {k: np.empty(n, dtype="<u2") for k, n in need.items()}
    offsets = Counter()
    with (OUT / "sources.idx").open("x") as out, path.with_suffix(".idx").open() as idx:
        for i, line in enumerate(idx):
            stage, off, k, row, _, n = line.split()
            if int(stage) > 1:
                break
            key = "papers" if k.endswith(".gz") else k
            if key not in streams or (stage == "1" and key in BASE + ["papers", "code", "code_extra"]):
                continue
            start = offsets[key]
            size = min(need[key] - start, int(n))
            if size:
                streams[key][start : start + size] = data[int(off) : int(off) + size]
                print(key, start, i, size, file=out)
                offsets[key] += size
    book = evidence("books")
    if sha(X / "books.bin") != book["sha"] or sha(X / "books.idx") != book["idx"]:
        raise ValueError("book identity")
    raw = np.memmap(X / "books.bin", dtype="<u2", mode="r")
    streams["books"][:] = raw[: need["books"]]
    offsets["books"] = need["books"]
    if offsets != need:
        raise ValueError("insufficient supply")
    return streams


def layout(slots):
    if len(slots) != 100:
        raise ValueError("shares")
    used = Counter()
    schedule = []
    # Assign the 41 common paper slots, then the 20 shared by A/B,
    # then A-only paper slots. Physical order is the common hash permutation.
    order = [*range(44), *range(80, 100), *range(44, 80)] if slots == ARMS["A"] else range(100)
    for i in order:
        k = slots[i]
        for j in range(ROWS):
            schedule.append((digest(f"29/{i}/{j}"), k, used[k]))
            used[k] += 1
    return sorted(schedule)


def build():
    check()
    OUT.mkdir(mode=0o700)
    streams = inputs()
    # Reject any identical full target block within or across stream types.
    seen = set()
    for arr in streams.values():
        from hashlib import sha256

        for raw in arr[1:].reshape(-1, WIDTH):
            h = sha256(raw).digest()
            if h in seen:
                raise ValueError("block collision")
            seen.add(h)
    results = {}
    for a, b, changed in [("A", "B", 36), ("B", "C", 20)]:
        left = layout(ARMS[a])
        right = layout(ARMS[b])
        if sum(x != y for x, y in zip(left, right, strict=True)) != changed * ROWS:
            raise ValueError("unaligned substitution")
    for arm, slots in ARMS.items():
        check()
        path = OUT / (arm + ".bin")
        idx = path.with_suffix(".idx")
        counts = Counter()
        with idx.open("x") as f, path.open("xb") as out:
            for _, kind, row in layout(slots):
                raw = streams[kind][row * WIDTH : (row + 1) * WIDTH + 1]
                raw.tofile(out)
                print(kind, row, file=f)
                markers = int((raw[1:] == EOS).sum())
                counts["eos"] += markers
                counts[kind] += WIDTH - markers
        if sum(counts.values()) != 1000 * 98304:
            raise ValueError("arm size")
        results[arm] = dict(counts=counts, idx=sha(idx), sha=sha(path))
    print(json.dumps(dict(arms=results, parents=sha(OUT / "sources.idx"), blocks=len(seen))))


if __name__ == "__main__":
    build()
