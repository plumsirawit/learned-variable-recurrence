"""Verify every scheduled span against the source and count actual unique exposure."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
import json

import numpy as np

from .frontier import check, W
from .bpe import evidence
from .mix import read, PASSES, SIZE
from .corpus import sha
from .pack import EOS
from .schedule import length


def validate():
    check()
    info = evidence("mix")
    path = W / "mixed.bin"
    if sha(path) != info["sha"] or sha(path.with_suffix(".idx")) != info["idx"]:
        raise ValueError("stream drift")
    stream = np.memmap(path, dtype="<u2", mode="r")
    sources = {}
    refs = {}
    for key, record in (evidence("papers") | evidence("library")).items():
        data, idx = read(key, record)
        sources[key] = data
        with idx.open() as f:
            refs[key] = [tuple(map(int, line.split()[1:])) for line in f]
    counts = Counter()
    positions = Counter()
    visits = Counter()
    cursor = 0
    consumed = Counter()
    smoke = Counter()
    with path.with_suffix(".idx").open() as f:
        for i, line in enumerate(f):
            if i % 10000 == 0:
                check()
            stage, start, k, row, off, n = line.split()
            stage, start, row, off, n = map(int, (stage, start, row, off, n))
            origin, size = refs[k][row]
            raw = sources[k][off : off + n]
            if (
                start != cursor
                or cursor // SIZE != stage
                or not np.array_equal(raw, stream[start : start + n])
            ):
                raise ValueError("misaligned stream")
            kind = k if k in PASSES else "papers"
            if k in PASSES:
                if (off, n) != (origin, size + 1) or stage < 4 - PASSES[k]:
                    raise ValueError("unexpected formal exposure")
                visits[k, row] += 1
            else:
                if off != origin + consumed[k, row] or off + n > origin + size + 1:
                    raise ValueError("extra paper exposure")
                consumed[k, row] += n
            for a, b in [(1, 32 * 98304 + 1), (len(stream) - 8 * 98304, len(stream))]:
                smoke[kind] += max(0, min(start + n, b) - max(start, a))
            positions[kind] += n - int(raw[-1] == EOS)
            counts[kind] += int(raw[-1] == EOS)
            cursor += n
    if cursor != len(stream) or any(n != PASSES[k] for (k, _), n in visits.items()):
        raise ValueError("exposure mismatch")
    for k, passes in PASSES.items():
        if positions[k] != passes * info["pool"][k]["content"]:
            raise ValueError("missing content")
    unique = positions["papers"] + sum(info["pool"][k]["content"] for k in PASSES)
    stats = evidence("supervised")
    schedule = W / "supervised.json"
    if sha(schedule) != stats["sha"]:
        raise ValueError("schedule")
    blocks = json.loads(schedule.read_text())
    targets, _ = read("simple", evidence("targets"))
    # Confirm by independent label slicing that each target ends at the document EOS.
    rows = Counter()
    for block in blocks:
        if not 3 <= len(block) <= 96 or length(block) > 4096:
            raise ValueError("batch")
        for j, off, size, loss, repeat in block:
            if targets[off + size] != EOS or not 0 < loss < size:
                raise ValueError("bad label")
            rows[j] += 1
    if (
        any(n > 2 for n in rows.values())
        or sum(n == 2 for n in rows.values()) != stats["kinds"]["whole"]["rows"]
    ):
        raise ValueError("repeat schedule")
    print(
        json.dumps(
            dict(
                unique_content=unique,
                repeated_content=sum(positions.values()) - unique,
                paper_docs=len(consumed),
                completed=counts["papers"],
                supervised_rows=len(rows),
                smoke=smoke,
            )
        )
    )


if __name__ == "__main__":
    validate()
