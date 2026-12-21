"""Synthetic storage benchmark. Numeric fixtures only, never part of a formal snapshot."""

import hashlib
import json
import os
import struct
import sys
from time import monotonic
from . import shards
from .custody_run import ROOT, active, private


def blocks(i, offset):
    for lo in range(offset, 500000, 2000):

        def rows():
            for j in range(lo, lo + 2000):
                raw = struct.pack("<I", 500000 * i + j) + bytes(3996)
                yield "source", hashlib.sha256(raw).digest(), raw, 0

        yield lo + 2000, rows()


def varied(i, offset):
    import numpy as np

    def sample(lo):
        rng = np.random.default_rng([i, lo])
        for batch in range(20):
            data = rng.integers(0, 8192, size=(100, 2000), dtype="<u2")
            for row in data:
                raw = row.tobytes()
                yield "source", hashlib.sha256(raw).digest(), raw, 0

    for lo in range(offset, 500000, 2000):
        yield lo + 2000, sample(lo)


def bench(root, generator):
    config = dict(roles=["source"], fixture=True)
    if generator == varied:
        config["distribution"] = "uniform8192"
    start = monotonic()
    parents = ["numeric-a", "numeric-b"]
    first, _ = shards.append(root, config, parents[:1], generator, active)
    pin, m = shards.append(root, config, parents, generator, active)
    written = monotonic()
    total = 0
    for rank in range(3):
        for cursor, raw, _ in shards.read(root, pin, "source", rank, 3):
            if total % 10000 == 0:
                active()
            total += 1
    done = monotonic()
    shards.require(
        total == 1000000 and sum(x["source"]["positions"] for x in m["totals"]) == 2000000000
    )
    print(
        json.dumps(
            dict(
                snapshot=pin,
                first=first,
                records=total,
                positions=2000000000,
                shards=len(m["chunks"]),
                write_s=written - start,
                read_s=done - written,
                bytes=sum(p.stat().st_size for p in root.iterdir()),
            )
        )
    )


if __name__ == "__main__":
    os.umask(0o077)
    active()
    if sys.argv[1] not in ("synthetic_1", "synthetic_2"):
        raise ValueError("fixture")
    dest = private(ROOT) / sys.argv[1]
    if dest.exists():
        raise ValueError("fresh benchmark only")
    bench(dest, blocks if dest.name == "synthetic_1" else varied)
