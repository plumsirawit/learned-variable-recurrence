"""Reconcile the outer assignment operator against every original proof and prior label."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from . import screen_training as parser
from .amended import read_graph, PAIRS
from .corpus import sha
from .f2_data import formal, key
from .frontier import digest
from .night import active, OUT
from .release import stamp
from .release_audit import write
from .screen_calibrate import data


def split(x, y, d):
    if d is None or type(d) is not int or d < 0 or not x.endswith(":="):
        raise ValueError("missing boundary")
    raw = y.encode()
    a, b = x + raw[:d].decode(), raw[d:].decode()
    if a + b != x + y or not a.endswith(":=") or not formal(a) or not formal(b):
        raise ValueError("value")
    return a, b


def impact(folder, shifts):
    affected = Counter()
    for k, u, x, y in map(json.loads, (folder / "direct.jsonl").open()):
        if k == "definition":
            continue
        d = shifts[u]
        if d is None:
            affected["incomplete_" + k] += 1
        elif d:
            affected[k] += 1
            if k == "whole":
                a, b = split(x, y, d)
                affected["answer_bytes_outside_proof"] += len(a.encode()) - len(x.encode())
            if (
                k == "segment"
                and len(x.encode()) < len((x + y).partition(":=")[0].encode()) + 2 + d
            ):
                affected["segment_inside_statement"] += 1
    return affected


def main():
    active()
    p, rec, groups, shifts = data()
    _, jobs, types = parser.roster()
    keys = {u for u, d in shifts.items() if d != 0}
    keys.update(
        sorted((u for u, d in shifts.items() if d == 0), key=lambda u: stamp(["recheck", u]))[:48]
    )
    requests = []
    family = defaultdict(list)
    for path, text, rows in jobs:
        selected = [r for r in rows if r["id"] in keys]
        if selected:
            requests.append((path, text, selected))
        for row in rows:
            u = row["id"]
            d = shifts[u]
            if d is None:
                continue
            x, y = split(row["head"], row["body"], d)
            if digest(x + y) != u:
                raise ValueError("span")
            family[key(dict(head=x))].append(u)
    repeated = [v for v in family.values() if len(v) > 1]
    with ThreadPoolExecutor(10) as pool:
        observed = {
            u: stamp([t, v, d])
            for rows in pool.map(parser.collect, requests)
            for u, t, v, d in rows
        }
    if observed.keys() != keys:
        raise ValueError("missing")
    with (p / "rows.jsonl").open() as f:
        for u, t, v, d in map(json.loads, f):
            if u in keys and observed[u] != stamp([t, v, d]):
                raise ValueError("replication")
    read_graph(2)
    folders = dict(v2=PAIRS[2][0], v3=PAIRS[3][0], v5=OUT / "v5b", extra=OUT / "extra_pack_a")
    changes = {k: impact(v, shifts) for k, v in folders.items()}
    dest = OUT / "bounds6"
    dest.mkdir(mode=0o700)
    result = dict(
        code=sha(Path(__file__)),
        input=sha(p / "receipt.json"),
        evidence=rec["result"],
        current_theorems=len(types),
        modules=len(jobs),
        complete_types=len(groups),
        incomplete=rec["incomplete"],
        shifted=sum(bool(d) for d in shifts.values()),
        controls=48,
        checked=len(observed),
        rechecked=write(dest / "checks.json", observed),
        shifts=write(dest / "shifts.json", shifts),
        family_collisions=write(dest / "families.json", repeated),
        collision_groups=len(repeated),
        affected=changes,
        uses=[],
        protected_inputs=0,
        training_authorization=False,
        release_approved=False,
    )
    write(dest / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
