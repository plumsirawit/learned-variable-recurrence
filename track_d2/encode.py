"""Content-addressed, untruncated document streams and masked proof targets."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import sys

import numpy as np

from .bpe import evidence, documents, tokenizer, rows
from .corpus import batches, sha
from .frontier import W, check
from .pack import EOS, RESPONSE, BOS

T = W / "tokens"


class Writer:
    def __init__(self, key):
        path = T / (key + ".bin")
        self.data = path.open("xb")
        self.index = path.with_suffix(".idx").open("x")
        self.stats = Counter()

    def append(self, uid, ids):
        if not ids or any(c.isspace() for c in uid):
            raise ValueError("invalid row")
        print(uid, self.stats["positions"], len(ids), file=self.index)
        np.asarray([*ids, EOS], dtype="<u2").tofile(self.data)
        self.stats.update(content=len(ids), positions=len(ids) + 1, docs=1)

    def finish(self):
        self.data.close()
        self.index.close()
        return dict(self.stats, sha=sha(self.data.name), idx=sha(self.index.name))


def encode(key):
    check()
    tok = tokenizer()
    writers = {}
    if key in ("dense", "intake2", "more"):
        items = (
            (r["kind"] + ("_extra" if key == "more" else ""), r.get("id") or r["parent"], r["text"])
            for r in rows(key)
        )
    else:
        items = ((key, uid, text) for uid, text in documents(key))
    for batch in batches(items, 32):
        enc = tok.encode_batch_fast([t for _, _, t in batch])
        for (kind, uid, text), result in zip(batch, enc, strict=True):
            if kind not in writers:
                writers[kind] = Writer(kind)
            out = writers[kind]
            ids = result.ids
            if out.stats["docs"] % 97 == 0 and tok.decode(ids) != text:
                raise ValueError("roundtrip")
            out.stats["bytes"] += len(text.encode())
            out.append(uid, ids)
    return {k: w.finish() for k, w in writers.items()}


def supervised():
    check()
    tok = tokenizer()
    stats = defaultdict(Counter)
    path = T / "simple.bin"
    offset = 0
    with path.open("xb") as f, path.with_suffix(".idx").open("x") as idx:
        for i, (uid, kind, prompt, target) in enumerate(rows("simple")):
            x = tok.encode(prompt).ids
            y = tok.encode(target).ids
            if not y or tok.decode(x) != prompt or tok.decode(y) != target:
                raise ValueError("encoding")
            n = len(x) + len(y) + 2
            c = stats[kind]
            c["total"] += 1
            if n > 4096:
                c["over"] += 1
                continue
            c.update(fit2048=int(n <= 2048), fit4096=1, targets=len(y), loss=len(y) + 1, positions=n)
            print(i, kind, offset, n, len(y) + 1, file=idx)
            np.asarray([BOS, *x, RESPONSE, *y, EOS], dtype="<u2").tofile(f)
            offset += n + 1
    return dict(kinds=stats, sha=sha(path), idx=sha(path.with_suffix(".idx")))


if __name__ == "__main__":
    mode = sys.argv[1]
    T.mkdir(mode=0o700, exist_ok=True)
    if mode == "sft":
        output = supervised()
    else:
        keys = sorted(evidence("rights")["shards"]) if mode == "papers" else ["dense", "intake2", "more"]
        with ProcessPoolExecutor(len(keys)) as pool:
            output = {k: v for result in pool.map(encode, keys) for k, v in result.items()}
    print(json.dumps(output))
