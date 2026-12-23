"""One bounded successor. Rebuild draws and validate recorded results without rerunning tactics."""

from collections import Counter
import json, re, sys, time
from pathlib import Path
from . import module_draw as m
from .module_draw import WORK, check, digest, immutable, private, require, reserve, s

PIN = "15f8f5d75b93afac88064e09b66b2b35c3ba6d3ff2ebbe145de5450d7720e855"


def run(attempts):
    require(s.f.sha(Path(m.__file__)) == PIN)
    b = m.b
    require(s.f.sha(Path(b.__file__)) == m.DRIVER)
    engine = digest([m.DRIVER, b.pilot.c.FRAME, PIN, s.f.sha(s.a.LEAN), b.command()])
    seen, union = set(), set()
    overall, steps, modules = Counter(), Counter(), Counter()
    receipts = []
    limit = time.monotonic() + 285
    for lane, label in enumerate(attempts):
        path = b.OUT / f"module_draw{lane}_{label}.json"
        while not path.exists() or not path.read_bytes().endswith(b"\n"):
            check()
            require(time.monotonic() < limit)
            time.sleep(2)
        check()
        raw = path.read_bytes()
        doc = json.loads(raw)
        receipts.append(s.sha256(raw).hexdigest())
        require(
            doc["finished"] and doc["engine"] == engine and doc["implementation"] == PIN
        )
        require(doc["lane"] == lane and doc["parent"] == b.pilot.c.FRAME)
        require(not any(doc[k] for k in ("training", "release", "uses", "grants")))
        root = private(WORK / f"module-draw-{engine}-{lane}")
        chosen, requests, excluded = m.inputs(lane)
        require(doc["excluded"] == excluded and doc["selected"] == digest(chosen))
        require(
            len(chosen) == m.DRAW == doc["complete"] == doc["scheduled"]
            and seen.isdisjoint(chosen)
        )
        seen.update(chosen)
        keys, unique = [], set()
        outcomes, actions, types = Counter(), Counter(), Counter()
        for key, req in zip(chosen, requests, strict=True):
            check()
            k = digest([engine, key, req])
            if isinstance(req, str):
                keys.append(k)
                types[req] += 1
                continue
            h = private(root / k).read_text()
            require(re.fullmatch("[0-9a-f]{64}", h))
            row = json.loads(private(root / h).read_bytes())
            require(
                digest(row) == h
                and row["input"] == k
                and set(row["results"]) <= b.chain.OUTCOMES
            )
            keys.append(h)
            source = req[0].encode()
            hold = bool(b.pilot.c.HOLD.search(req[0]))
            types["directive_hold" if hold else "submitted"] += 1
            for result, group in zip(row["results"], req[1][1], strict=True):
                require((result == "directive_hold") == hold)
                outcomes[result] += 1
                actions[result] += len(group)
                if result == "match":
                    unique.update(
                        digest([goal, source[a:z].decode()]) for goal, (a, z) in group
                    )
        require(
            digest(keys) == doc["commitment"]
            and outcomes == doc["counts"]
            and actions == doc["steps"]
            and types == doc["modules"]
        )
        pairs = private(root / ("pairs-" + digest(keys))).read_bytes()
        require(
            pairs == s.encode(sorted(unique))
            and digest(sorted(unique)) == doc["pairs"]
            and len(unique) == doc["unique"]
        )
        overall.update(outcomes)
        steps.update(actions)
        modules.update(types)
        union.update(unique)
        print("checked", lane + 1, flush=True)
    require(len(seen) == m.DRAW * m.LANES == sum(modules.values()))
    return dict(
        implementation=s.f.sha(Path(__file__)),
        engine=engine,
        receipts=receipts,
        modules=modules,
        complete=len(seen),
        blocks=overall,
        steps=steps,
        unique_pairs=len(union),
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    label, *attempts = sys.argv[1:]
    require(
        label.isdigit()
        and len(attempts) == m.LANES
        and all(a.isdigit() for a in attempts)
    )
    dest = m.b.OUT / f"module_readback{label}.json"
    require(not dest.exists())
    with reserve("pc_modulereadback", 375, 1):
        check(375)
        result = run(attempts)
        check()
        immutable(dest, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode())
