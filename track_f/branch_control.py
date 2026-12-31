"""F06 follow-up on the same training heads. No new generation or custody access."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path

from . import branching as b, pilot as p

PRIOR = "d367888b539f1e75686ced74d2677e9df32692dd624ae13c7b56f51abe73594e"
TACTIC = f" by induction t <;> simp_all [{b.DEFS}, Nat.add_mul, Nat.mul_add] <;> omega"


def run():
    p.guard()
    p.runtime()
    p.require(p.sha(p.BWRAP) == p.PIN and p.sha(p.VOCAB) == p.TOKENIZER)
    p.require(len(os.sched_getaffinity(0)) <= 4)
    p.require(p.WORK.resolve() == p.WORK and p.WORK.stat().st_uid == os.getuid())
    p.require(not p.WORK.stat().st_mode & 0o077)
    lock = (p.WORK / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    ledger = [line.split("\t") for line in p.LEDGER.read_text().splitlines()[1:]]
    p.require(sum(float(r[3]) for r in ledger if r[1].startswith("track-f")) + 480 < 3600)
    base = p.WORK / ("branching_" + p.sha(Path(b.__file__)))
    p.require(p.sha(base / "receipt.json") == PRIOR)
    parent = json.loads((base / "receipt.json").read_bytes())
    rows = [
        json.loads((base / (key + ".json")).read_bytes())
        for key, role in b.design().items() if role == "train"
    ]
    p.require(p.pin(p.encode(rows)) == parent["rows"])
    root = p.WORK / ("control_" + p.sha(Path(__file__)))
    root.mkdir(exist_ok=True)
    plan = p.write(root / "plan.json", dict(parent=PRIOR, tactic=TACTIC, uses=[]))

    def one(row):
        path = root / (row["key"] + ".json")
        if not path.exists():
            result = b.verify(row["head"], TACTIC)
            if result == "ok":
                p.require(b.verify(row["head"], TACTIC) == "ok")
            p.guard()
            p.write(path, dict(plan=plan, result=result))
        item = json.loads(path.read_bytes())
        p.require(item["plan"] == plan)
        return item["result"]

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, rows))
    p.guard()
    hard = [outcome for row, outcome in zip(rows, results, strict=True)
            if all(row["outcomes"][c] == "rejected" for c in b.CONTROLS)]
    receipt = dict(plan=plan, parent=PRIOR, all=Counter(results), initial_residual=Counter(hard),
                   rows=p.pin(p.encode(results)), admitted=0, uses=[], training=False, release=False)
    print(p.write(root / "receipt.json", receipt), receipt)
