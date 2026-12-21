"""Count statement keys and distinct answer bodies. Priority affects marginal yield."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
import json

from .acquire import X
from .bpe import E
from .frontier import check
from .corpus import sha


def net():
    check()
    total = set()
    bodies = set()
    stats = defaultdict(Counter)
    local = defaultdict(set)
    for row in map(json.loads, (E / "survey2.jsonl").read_text().splitlines()):
        k = row["key"]
        c = stats[k]
        c.update(row["counts"])
        p = X / "survey2" / f"{row['idx']:02}.idx"
        if sha(p) != row["sha"]:
            raise ValueError("survey drift")
        with p.open() as f:
            for line in f:
                uid, i, kind, h, n = line.split()
                if kind == "statement":
                    if uid in local[k]:
                        c["repeat_headers"] += 1
                        continue
                    local[k].add(uid)
                    c.update(problems=1, bpe=int(n))
                    if uid not in total:
                        c.update(marginal=1, net_bpe=int(n))
                        total.add(uid)
                    continue
                if (uid, h) in bodies:
                    c["repeat_bodies"] += 1
                    continue
                bodies.add((uid, h))
                c[kind] += 1
                c[kind + "_bpe"] += int(n)
    print(json.dumps(stats))


if __name__ == "__main__":
    net()
