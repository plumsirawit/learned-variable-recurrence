"""Frozen global SFT batches. Whole proofs twice, other views once."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
import json

from .bpe import rows, evidence
from .frontier import digest, check, W
from .mix import read
from .corpus import sha
from .pack import RESPONSE, EOS, BOS


def quarantine():
    path = W / "training.keys"
    if sha(path) != evidence("quality")["keys"]["sha"]:
        raise ValueError("approval index mismatch")
    excluded = set()
    with path.open() as f:
        for line in f:
            if '"sft"' in line and '"dense"' in line:
                pairs = json.loads(line.split(" ", 1)[1])
                excluded.update(uid for r, uid in pairs if r == "sft")
    return excluded


def groups(order):
    # Global batch of 96 rows. Split the penultimate batch to avoid
    # a very small final update.
    items = sorted(order, key=lambda t: (t[2], digest(f"29/{t[0]}/{t[4]}")))
    blocks = [items[i : i + 96] for i in range(0, len(items), 96)]
    if len(blocks[-1]) < 24:
        blocks[-2:] = [blocks[-2][:48], blocks[-2][48:] + blocks[-1]]
    return sorted(blocks, key=lambda b: digest("29/batch/" + str(b[0])))


def length(block):
    return ((max(x[2] for x in block) + 63) // 64) * 64


def make():
    check()
    excluded = quarantine()
    target = evidence("targets")
    data, idx = read("simple", target)
    stats = defaultdict(Counter)
    items = [[], []]
    with idx.open() as f:
        for j, (line, (uid, kind, _, _)) in enumerate(zip(f, rows("simple"), strict=True)):
            i, k, off, n, loss = line.split()
            off, n, loss = map(int, (off, n, loss))
            if (
                int(i) != j
                or k != kind
                or data[off] != BOS
                or data[off + n] != EOS
                or data[off + n - loss] != RESPONSE
                or not 1 < loss < n <= 4096
            ):
                raise ValueError("supervision alignment")
            c = stats[k]
            if uid in excluded:
                c["excluded"] += 1
                continue
            c.update(rows=1, targets=loss - 1, positions=n, loss=loss)
            for repeat in range(2 if k == "whole" else 1):
                sweep = repeat if k == "whole" else int(digest(f"29/{j}"), 16) % 2
                items[sweep].append((j, off, n, loss, repeat))
                c.update(exposures=1, trained=loss, processed=n)
    result = groups(items[0]) + groups(items[1])
    if any(len({x[0] for x in b}) != len(b) for b in result):
        raise ValueError("duplicate in batch")
    dest = W / "supervised.json"
    with dest.open("x") as f:
        json.dump(result, f)
    print(
        json.dumps(
            dict(
                kinds=stats,
                updates=len(result),
                padded=sum(length(b) * len(b) for b in result),
                longest=max(map(length, result)),
                sha=sha(dest),
            )
        )
    )


if __name__ == "__main__":
    make()
