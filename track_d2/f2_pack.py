"""Pack one formal pass without cycling. Preserve full, masked supervised targets."""

from collections import Counter, defaultdict
from hashlib import sha256
import json

import numpy as np

from .corpus import batches, sha
from .frontier import check, digest
from .f2_data import F, DENSE, evidence
from .f2_bpe import load


def packed_batch(tok, controls, batch):
    enc = tok.encode_batch_fast([s for k, uid, x, y in batch for s in (x, y)])
    for (k, uid, x, y), a, b in zip(batch, enc[::2], enc[1::2], strict=True):
        left, right = a.ids, b.ids
        if tok.decode(left) != x or tok.decode(right) != y or not left:
            raise ValueError("lossy record")
        if (k == "state" or k not in DENSE) != bool(right):
            raise ValueError("target channel")
        if k in DENSE and not right:
            ids = [*left, controls["eos"]]
        else:
            ids = [controls[k], *left, controls["response"], *right, controls["eos"]]
        yield k, uid, ids, len(left), len(right)


def length(block):
    return ((max(x[2] for x in block) + 63) // 64) * 64


def schedule(items):
    ordered = sorted(items, key=lambda r: (r[2], digest(str(r[0]))))
    blocks = [ordered[j : j + 96] for j in range(0, len(items), 96)]
    if len(blocks[-1]) < 24:
        blocks[-2:] = [blocks[-2][:48], blocks[-2][48:] + blocks[-1]]
    return sorted(blocks, key=lambda b: digest("F2/29/" + str(b[0])))


def pack():
    check()
    raise RuntimeError("Historical F2 repacking is disabled under release policy")


def pack_to(dest, tok, c, examples_iter, source, tokenizer, vocab_size):
    dest.mkdir(mode=0o700)
    stats = defaultdict(Counter)
    examples = []
    dense = []
    body_ids = defaultdict(set)
    pos = 0
    line = 0
    with (dest / "sft.bin").open("xb") as f, (dest / "sft.idx").open("x") as idx:
        for batch in batches(examples_iter, 256):
            check()
            for k, uid, ids, n, m in packed_batch(tok, c, batch):
                line += 1
                st = stats[k]
                st.update(records=1, content=n + m)
                raw = np.asarray(ids, dtype="<u2")
                if k in DENSE:
                    dense.append((digest(f"F2/29/{line}"), line, k, uid, raw))
                    st.update(positions=len(ids))
                else:
                    size = len(ids) - 1
                    if size > 4096:
                        st["oversize"] += 1
                        continue
                    body_ids[k].add(sha256(raw[-1 - m : -1]).digest())
                    st.update(fit2048=int(size <= 2048), fit4096=1, answer=m, loss=m + 1, processed=size)
                    print(line, k, uid, pos, size, m + 1, file=idx)
                    examples.append([line, pos, size, m + 1])
                    raw.tofile(f)
                    pos += len(ids)
    blocks = schedule(examples)
    with (dest / "schedule.json").open("x") as f:
        json.dump(blocks, f)
    for k, v in body_ids.items():
        stats[k]["different_answers"] = len(v)
    cursor = 0
    seen = set()
    duplicates = 0
    with (dest / "dense.bin").open("xb") as f, (dest / "dense.idx").open("x") as idx:
        for _, i, k, uid, raw in sorted(dense):
            h = sha256(raw).digest()
            if h in seen:
                duplicates += 1
                stats[k]["positions"] -= len(raw)
                stats[k]["content"] -= len(raw) - 1 - (2 if k == "state" else 0)
                continue
            seen.add(h)
            print(i, k, uid, cursor, len(raw), file=idx)
            raw.tofile(f)
            cursor += len(raw)
    receipt = dict(
        representation="F2",
        schema=1,
        records=source,
        tokenizer=tokenizer,
        vocab=vocab_size,
        controls=c,
        files={p.name: sha(p) for p in sorted(dest.iterdir())},
        channels=stats,
        duplicate_dense=duplicates,
        dense_positions=cursor,
        dense_content=sum(stats[k]["content"] for k in DENSE),
        supervised_rows=len(examples),
        updates=len(blocks),
        padded=sum(length(b) * len(b) for b in blocks),
        longest=max(map(length, blocks)),
    )
    return receipt


def validate():
    meta = evidence("packed")
    if (
        meta["representation"] != "F2"
        or meta["tokenizer"] != evidence("rebuild")["sha"]
        or meta["records"] != evidence("records")["sha"]
        or meta["vocab"] != evidence("bpe")["choice"]
    ):
        raise ValueError("lineage mismatch")
    dest = F / "packed"
    if set(meta["files"]) != {"dense.bin", "dense.idx", "sft.bin", "sft.idx", "schedule.json"}:
        raise ValueError("unexpected role")
    for file, h in meta["files"].items():
        if sha(dest / file) != h:
            raise ValueError("input drift")
    _, c = load()
    if c != meta["controls"]:
        raise ValueError("wrong reserved ids")
    return meta


if __name__ == "__main__":
    pack()
