"""Exact rolling 32-token windows, never spanning fields, prompts or controls."""

from collections import defaultdict
import json

from .f2_data import F, DENSE
from .f2_pack import validate
from .frontier import check


def coverage(raw, seen, width=32):
    """Mark positions covered by matches to earlier windows, even within a field."""
    covered = end = 0
    for start in range(0, len(raw) - 2 * width + 1, 2):
        key = raw[start : start + 2 * width]
        if key in seen:
            right = start + 2 * width
            covered += right - max(end, start)
            end = right
        else:
            seen.add(key)
    return covered // 2


def main():
    check()
    packed = validate()
    folder = F / "packed"
    fields = defaultdict(list)
    for mode in ("dense", "sft"):
        data = (folder / (mode + ".bin")).read_bytes()
        sep = packed["controls"]["response"].to_bytes(2, "little")
        for line in (folder / (mode + ".idx")).read_text().splitlines():
            i, kind, uid, off, n, *loss = line.split()
            start, end = int(off), int(off) + int(n)
            if loss:
                start = end - int(loss[0]) + 1
            else:
                end -= 1
            if kind == "state":
                cut = next(j for j in range(start + 1, end) if data[2 * j : 2 * j + 2] == sep)
                fields[kind].append(data[2 * (start + 1) : 2 * cut])
                start = cut + 1
            fields[kind].append(data[2 * start : 2 * end])
    seen = set()
    result = {}
    for k in ("source", "definition", "state", "term", "subterm", "whole", "action", "segment"):
        tokens = covered = windows = 0
        before = len(seen)
        for i, raw in enumerate(fields[k]):
            if i % 5000 == 0:
                check()
            tokens += len(raw) // 2
            windows += max(0, len(raw) // 2 - 31)
            covered += coverage(raw, seen)
        if tokens != packed["channels"][k]["content" if k in DENSE else "answer"]:
            raise ValueError("field drift")
        result[k] = dict(tokens=tokens, windows=windows, new_windows=len(seen) - before, covered=covered)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
