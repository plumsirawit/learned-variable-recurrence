"""Bind read-back step occurrences to exact declaration and trace offsets. No grants."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip, json, sys, tarfile
from . import range_union as u, module_range as m, module_draw as pilot
from .range_union import (
    WORK,
    OUT,
    check,
    digest,
    immutable,
    private,
    require,
    reserve,
    s,
)

PIN = "a045cdc8788bc62b382ac3cc08d7ca796b4d6e7eebcf7fb2ea4012f9af39545c"


def initial(lane, doc, folder):
    chosen, requests, _ = pilot.inputs(lane)
    require(digest(chosen) == doc["selected"])
    keys = []
    for key, req in zip(chosen, requests, strict=True):
        k = digest([doc["engine"], key, req])
        if isinstance(req, str):
            keys.append(k)
            continue
        h = private(folder / k).read_text()
        require(u.re.fullmatch("[0-9a-f]{64}", h))
        row = json.loads(private(folder / h).read_bytes())
        require(digest(row) == h and row["input"] == k)
        keys.append(h)
        raw = req[0].encode()
        for result, group in zip(row["results"], req[1][1], strict=True):
            if result == "match":
                for step, (goal, (lo, hi)) in enumerate(group):
                    yield key, k, h, group[0][1][0], len(group), step, lo, hi, digest(
                        [goal, raw[lo:hi].decode()]
                    ), True
    require(digest(keys) == doc["commitment"])


def rows(parent):
    for lane in range(m.LANES):
        check()
        if str(lane) in parent["excluded_ranges"]:
            continue
        mode = "draw" if lane < 4 else "range"
        attempt = 2 if str(lane) in parent["resumed_from"] else 1
        doc = json.loads((OUT / f"module_{mode}{lane}_{attempt}.json").read_bytes())
        folder = private(WORK / f"module-{mode}-{doc['engine']}-{lane}")
        if lane < 4:
            values = list(initial(lane, doc, folder))
        else:
            values = json.loads(
                private(folder / ("surfaces-" + doc["commitment"])).read_bytes()
            )
            require(digest(values) == doc["surfaces"])
        require(len(values) == doc["steps"].get("match", 0))
        for key, k, h, start, n, step, lo, hi, uid, ok in values:
            require(ok)
            yield tuple(key), [lo, hi, uid, k, h, start, n, step]


def run():
    s.room(64 << 20)
    path = OUT / "range_union8.json"
    require(s.f.sha(path) == PIN)
    parent = json.loads(path.read_bytes())
    wanted = set()
    require(u.union(parent["parents"], collect=wanted) == parent)
    grouped = defaultdict(list)
    for key, row in rows(parent):
        grouped[key].append(row)
    check()
    path = OUT / "parent_spans1.json"
    require(s.f.sha(path) == m.seq.d.PARENT)
    ref = json.loads(path.read_bytes())
    root = private(WORK / ("parents-" + ref["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == ref["commitment"])
    data, sums = s.d.archive()
    files = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    find = {h: k for k, h in files.items()}
    require(len(find) == len(files) == 8743)
    goals = defaultdict(set)
    pairs = defaultdict(set)
    declarations = set()
    counts = Counter()
    engine = digest([PIN, s.f.sha(Path(__file__)), m.seq.d.PARENT, s.d.ARCHIVE])
    dest = WORK / ("diagnostic-parents-" + engine)
    dest.mkdir(mode=0o700, exist_ok=True)
    private(dest)
    commitments = []
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        members = {x.name: x for x in tar}
        require(members.keys() == files.keys())
        for h in hashes:
            check()
            block = json.loads(private(root / h).read_bytes())
            require(
                digest(block) == h
                and not block["uses"]
                and block["engine"] == ref["engine"]
            )
            output = []
            for blob, trace, bindings in block["rows"]:
                key = (blob, trace)
                matches = grouped.pop(key, None)
                if not matches:
                    continue
                raw = tar.extractfile(members[find[trace]]).read()
                require(sha256(raw).hexdigest() == trace)
                item = json.loads(gzip.decompress(raw))
                require(not item["errors"])
                index = defaultdict(list)
                for entry in bindings:
                    index[tuple(entry[-2:])].append(entry)
                steps = []
                for lo, hi, uid, k, r, start, n, step in matches:
                    [entry] = index[lo, hi]
                    i, l, end, name, v, z, _, _ = entry
                    action = item["tactics"][i]
                    goal, tac = action["goals"], action["tactic"]
                    require(digest([goal, tac]) == uid and uid in wanted)
                    require(l <= name < v < lo < hi <= z <= end and 0 <= step < n)
                    declaration = digest([key, l, end])
                    goals[digest(goal)].add(declaration)
                    pairs[uid].add(declaration)
                    declarations.add(declaration)
                    counts[
                        (
                            "single"
                            if n == 1
                            else "closing" if step == n - 1 else "nonfinal"
                        )
                    ] += 1
                    steps.append([entry, uid, k, r, start, n, step])
                output.append([key, steps])
                counts["modules_with_matches"] += 1
                counts["steps"] += len(steps)
            raw = s.encode(output)
            pin = sha256(raw).hexdigest()
            immutable(dest / pin, raw)
            require(private(dest / pin).read_bytes() == raw)
            commitments.append(pin)
    require(
        not grouped
        and pairs.keys() == wanted
        and counts["steps"] == parent["counts"]["matched_steps"]
    )
    require(len(declarations) == parent["counts"]["matched_blocks"])
    counts.update(
        declarations=len(declarations),
        goals=len(goals),
        pairs=len(pairs),
        shared_goals=sum(len(v) > 1 for v in goals.values()),
        shared_pairs=sum(len(v) > 1 for v in pairs.values()),
    )
    record = dict(
        engine=engine,
        parts=commitments,
        counts=counts,
        training=False,
        uses=[],
        release=False,
        grants=0,
    )
    immutable(dest / "index", s.encode(record))
    return dict(
        parent=PIN,
        implementation=s.f.sha(Path(__file__)),
        index=digest(record),
        engine=engine,
        counts=counts,
        training=False,
        uses=[],
        release=False,
        grants=0,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    target = OUT / f"range_parents{label}.json"
    require(label.isdigit() and not target.exists())
    with reserve("pc_rangeparents", 245, 1):
        check(245)
        result = run()
        check()
        immutable(
            target, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        )
