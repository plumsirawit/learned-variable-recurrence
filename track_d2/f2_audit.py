"""Audit projected examples, token boundaries, parent split and full loss masks."""

from collections import Counter
from hashlib import sha256
import json

import numpy as np

from .frontier import check, split
from .corpus import sha
from .f2_data import evidence, F, DENSE
from .f2_bpe import records
from .rehearse import STORE, supervise, GLOBAL
from .f2_pack import validate, length


def audit():
    check()
    info = validate()
    parent = F / "formal/parents.jsonl"
    if sha(parent) != evidence("records")["parents"]:
        raise ValueError("parent drift")
    parents = {}
    groups = {"dense": set(), "sft": set()}
    for uid, k, p, oid, h in map(json.loads, parent.read_text().splitlines()):
        if k != split(p) or k not in groups or uid in parents:
            raise ValueError("invalid family")
        parents[uid] = k
        groups[k].add(h)
    overlaps = len(groups["dense"] & groups["sft"])
    if overlaps:
        raise ValueError("overlap")
    links = {}
    for i, (k, uid, x, y) in enumerate(records(), 1):
        if parents[uid] != ("dense" if k in DENSE else "sft"):
            raise ValueError("split mismatch")
        links[i] = (k, uid)
    seen = set()
    c = info["controls"]
    exposure = Counter()
    supervised = {}
    for mode in ["dense", "sft"]:
        check()
        data = np.memmap(STORE / (mode + ".bin"), mode="r", dtype="<u2")
        cursor = 0
        windows = set()
        if int(data.max()) >= info["vocab"]:
            raise ValueError("reserved range")
        with (STORE / (mode + ".idx")).open() as f:
            for line in f:
                i, k, uid, off, n, *rest = line.split()
                i, off, n = map(int, (i, off, n))
                if (
                    off != cursor
                    or i in seen
                    or links[i] != (k, uid)
                    or (mode == "dense") != (k in DENSE)
                ):
                    raise ValueError("invalid mapping")
                seen.add(i)
                end = off + n + int(mode == "sft")
                if data[end - 1] != c["eos"]:
                    raise ValueError("missing end")
                if mode == "dense":
                    for a, b in [(1, 32 * GLOBAL + 1), (len(data) - 8 * GLOBAL, len(data))]:
                        exposure[k] += max(0, min(b, end) - max(a, off))
                else:
                    (m,) = rest
                    supervised[i] = (off, n, int(m))
                cursor = end
        if cursor != len(data):
            raise ValueError("unaccounted tail")
        if mode == "dense":
            for j in range(1, len(data) - 2047, 2048):
                h = sha256(data[j : j + 2048]).digest()
                if h in windows:
                    raise ValueError("repeated full window")
                windows.add(h)
            n_windows = len(windows)
    if seen != links.keys():
        raise ValueError("missing projection")
    schedule = json.loads((STORE / "schedule.json").read_text())
    counted = set()
    losses = 0
    for block in schedule:
        check()
        for i, off, n, m in block:
            if i in counted or supervised.get(i) != (off, n, m) or n > 4096:
                raise ValueError("repeated label")
            counted.add(i)
            ids = data[off : off + n + 1].tolist()
            if ids[0] != c[links[i][0]] or n - ids.index(c["response"]) != m:
                raise ValueError("boundary")
        _, y = supervise([data[off : off + n + 1].tolist() for _, off, n, m in block], length(block), c)
        losses += int((y != -100).sum())
    if len(counted) != info["supervised_rows"] or losses != sum(
        r.get("loss", 0) for r in info["channels"].values()
    ):
        raise ValueError("loss mismatch")
    print(
        json.dumps(
            dict(
                parent_keys=len(parents),
                shared_keys=overlaps,
                supervised=len(counted),
                losses=losses,
                aligned_dense_windows=n_windows,
                smoke=exposure,
            )
        )
    )


if __name__ == "__main__":
    audit()
