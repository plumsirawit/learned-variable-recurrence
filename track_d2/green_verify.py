"""Reconcile each approved release example, mask and exposure over the new pack."""

from collections import Counter
import json
import sys
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer

from .corpus import batches, sha
from .policy_v4 import verify_pack
from .f2_pack import packed_batch, length
from .f2_overlap import coverage
from .frontier import check
from .rehearse import supervise, GLOBAL


def census(base, green):
    _, m = verify_pack(base, green)
    return reconcile(base, green, m)


def reconcile(base, green, m):
    """Check bytes and masks after the caller has independently pinned the graph."""
    tok = Tokenizer.from_file(str(green / "tokenizer.json"))
    folder = green / "packed"
    entries = {}
    xys = {}
    totals = Counter()
    near = set()
    for role in ("dense", "sft"):
        data = (folder / (role + ".bin")).read_bytes()
        offset = 0
        for line in (folder / (role + ".idx")).read_text().splitlines():
            i, k, u, p, n, *loss = line.split()
            i, p, n = map(int, [i, p, n])
            if i in entries or p != offset or (role == "dense") != (k in ("source", "definition")):
                raise ValueError("index drift")
            offset += n + int(role == "sft")
            raw = data[p * 2 : offset * 2]
            entries[i] = (k, u, raw)
            if role == "dense":
                totals["recurring"] += coverage(raw[:-2], near)
            else:
                xys[i] = [i, p, n, int(loss[0])]
        if len(data) != 2 * offset:
            raise ValueError("unaccounted positions")
    i = 0
    with (base / "direct.jsonl").open() as f:
        for batch in batches(map(json.loads, f), 256):
            check()
            for k, u, ids, n, b in packed_batch(tok, m["controls"], batch):
                i += 1
                if entries.pop(i) != (k, u, np.asarray(ids, dtype="<u2").tobytes()):
                    raise ValueError("re-encoding mismatch")
                totals[k] += 1
    schedule = json.loads((folder / "schedule.json").read_bytes())
    for block in schedule:
        seq = []
        for row in block:
            row_id, p, n, loss = row
            if row != xys.pop(row_id):
                raise ValueError("row")
            seq.append(np.frombuffer(data, dtype="<u2", offset=p * 2, count=n + 1).tolist())
        _, y = supervise(seq, length(block), m["controls"])
        totals["labels"] += int((y != -100).sum())
    if (
        i != sum(s.get("records", 0) for s in m["channels"].values())
        or entries
        or xys
        or totals["labels"] != sum(s.get("loss", 0) for s in m["channels"].values())
    ):
        raise ValueError("bad schedule")
    steps, tail = divmod(m["dense_positions"] - 1, GLOBAL)
    return dict(
        manifest=sha(green / "manifest.json"),
        verified=totals,
        rows=i,
        steps=steps,
        tail=tail,
        full_batch_predictions=steps * GLOBAL,
        predictions_per_parameter={
            str(p): steps * GLOBAL / p for p in [46000000, 126642432, 1000000000]
        },
    )


if __name__ == "__main__":
    print(json.dumps(census(*map(Path, sys.argv[1:])), indent=2))
