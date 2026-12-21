"""CPU-only rehearsal of the proposed F2 schedule. No model or optimizer construction."""

from collections import Counter
from hashlib import sha256
import json
from math import ceil

import numpy as np

from .f2_pack import validate, length
from .f2_cost import estimate
from .rehearse import GLOBAL, WORLD, STORE, rate, supervise
from .frontier import check
from .train import stream


def main():
    check()
    info = validate()
    forecast = estimate()
    steps = forecast["steps"]
    batches = json.loads((STORE / "schedule.json").read_text())
    data = np.memmap(STORE / "dense.bin", mode="r", dtype="<u2")
    labels = np.memmap(STORE / "sft.bin", mode="r", dtype="<u2")
    roles = Counter()
    parents = Counter()
    trace = sha256()
    dig = sha256()
    for line in (STORE / "dense.idx").read_text().splitlines():
        _, kind, uid, offset, size = line.split()
        left = max(int(offset), 1)
        right = min(int(offset) + int(size), 1 + steps * GLOBAL)
        roles[kind] += max(0, right - left)
        parents[uid] += max(0, right - left)
    for i in range(steps):
        check()
        trace.update(f"dense/{i}/{rate(i,steps,20,3e-4).hex()}\n".encode())
        for j in range(4):
            for rank in range(WORLD):
                start = i * GLOBAL + j * GLOBAL // 4
                x, y = stream(data, start, rank, 4, 2048, "cpu")
                if not np.array_equal(x.numpy().ravel()[1:], y.numpy().ravel()[:-1]):
                    raise ValueError("shift mismatch")
                dig.update(y.numpy().astype("<u2").tobytes())
    if (
        sum(roles.values()) != steps * GLOBAL
        or dig.digest() != sha256(data[1 : 1 + steps * GLOBAL]).digest()
    ):
        raise ValueError("rank or accumulation drift")
    total = 0
    seen = set()
    per_rank = [0] * WORLD
    for i, b in enumerate(batches):
        check()
        n = length(b)
        batch = 8192 // n
        denom = sum(m for _, _, _, m in b)
        trace.update(f"sft/{i}/{n}/{denom}/{rate(i,len(batches),24,3e-5).hex()}\n".encode())
        count = 0
        for rank in range(WORLD):
            local = b[rank::WORLD]
            for k in range(0, len(local), batch):
                rows = local[k : k + batch]
                if any(idx in seen for idx, *_ in rows):
                    raise ValueError("repeat")
                seen.update(idx for idx, *_ in rows)
                _, y = supervise(
                    [labels[p : p + s + 1].tolist() for _, p, s, _ in rows], n, info["controls"]
                )
                per_rank[rank] += len(rows)
                count += int((y != -100).sum())
        if count != denom:
            raise ValueError("bad loss denominator")
        total += count
    if len(seen) != info["supervised_rows"] or total != sum(
        c.get("loss", 0) for c in info["channels"].values()
    ):
        raise ValueError("supervision mismatch")
    weights = sorted([v for v in parents.values() if v], reverse=True)
    print(
        json.dumps(
            dict(
                dense_predictions=roles,
                dense_sha=dig.hexdigest(),
                positions_top_one_percent=sum(weights[: ceil(0.01 * len(weights))]),
                largest_parent=weights[0],
                represented_parents=len(weights),
                sft_rows=per_rank,
                labels=total,
                lr_and_batch_sha=trace.hexdigest(),
                updates=steps + len(batches),
            )
        )
    )


if __name__ == "__main__":
    main()
