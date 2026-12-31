"""One bounded successor. Rebuild draws and validate recorded results without rerunning tactics."""

from collections import Counter
import json, re, sys, time
from pathlib import Path
from . import module_range as m
from .module_range import WORK, check, digest, immutable, private, require, reserve, s

PIN = "e0fa0b83f58a46d147faefe2442baa46ecd5043f6e91c1f6c58901a5fa0b0762"


def run(first, attempts):
    require(s.f.sha(Path(m.__file__)) == PIN)
    b = m.b
    require(s.f.sha(Path(b.__file__)) == m.DRIVER)
    engine = digest([m.DRIVER, b.pilot.c.FRAME, PIN, s.f.sha(s.a.LEAN), b.command()])
    seen, union = set(), set()
    overall, steps, modules = Counter(), Counter(), Counter()
    receipts = {}
    clean = set()
    limit = time.monotonic() + 285
    pending = {
        i: b.OUT / f"module_range{i}_{a}.json" for i, a in enumerate(attempts, first)
    }
    while pending:
        ready = [
            i
            for i, p in pending.items()
            if p.exists() and p.read_bytes().endswith(b"\n")
        ]
        if not ready:
            check()
            require(time.monotonic() < limit)
            time.sleep(2)
            continue
        lane = min(ready)
        path = pending.pop(lane)
        check()
        raw = path.read_bytes()
        doc = json.loads(raw)
        receipts[lane] = s.sha256(raw).hexdigest()
        require(
            doc["finished"] and doc["engine"] == engine and doc["implementation"] == PIN
        )
        require(doc["lane"] == lane and doc["parent"] == b.pilot.c.FRAME)
        require(not any(doc[k] for k in ("training", "release", "uses", "grants")))
        root = private(WORK / f"module-range-{engine}-{lane}")
        chosen, requests, excluded = m.inputs(lane)
        require(
            doc["prior_sample_modules"] == excluded
            and doc["selected"] == digest(chosen)
        )
        require(
            len(chosen) == doc["complete"] == doc["scheduled"]
            and seen.isdisjoint(chosen)
        )
        seen.update(chosen)
        keys, unique, surfaces = [], set(), []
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
                    for index, (goal, (a, z)) in enumerate(group):
                        text = source[a:z].decode()
                        uid = digest([goal, text])
                        unique.add(uid)
                        ok = (
                            s.f.goal(goal)
                            and "\n\n" not in goal
                            and s.f.formal(text.strip())
                            and len(text) <= 192
                            and s.f.clean(text) == text
                        )
                        surfaces.append(
                            [
                                key,
                                k,
                                h,
                                group[0][1][0],
                                len(group),
                                index,
                                a,
                                z,
                                uid,
                                ok,
                            ]
                        )
                        if ok:
                            clean.add(digest([goal, text.strip()]))
        require(doc["prior"] == m.PRIOR and doc["surfaces"] == digest(surfaces))
        require(
            private(root / ("surfaces-" + digest(keys))).read_bytes()
            == s.encode(surfaces)
        )
        require(sum(z[-1] for z in surfaces) == doc["lexical_steps"])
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
        print("checked", len(receipts), flush=True)
    require(
        len(seen)
        == min(8743 - first * m.DRAW, m.DRAW * len(attempts))
        == sum(modules.values())
    )
    return dict(
        implementation=s.f.sha(Path(__file__)),
        engine=engine,
        receipts=receipts,
        lexical_pairs=len(clean),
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
    label, start, *attempts = sys.argv[1:]
    require(
        label.isdigit()
        and start.isdigit()
        and m.FIRST <= int(start)
        and 1 <= len(attempts) <= 12
        and int(start) + len(attempts) <= m.LANES
        and all(a.isdigit() for a in attempts)
    )
    dest = m.b.OUT / f"range_readback{start}_{label}.json"
    require(not dest.exists())
    with reserve("pc_rangereadback" + start, 375, 1):
        check(375)
        result = run(int(start), attempts)
        check()
        immutable(dest, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode())
