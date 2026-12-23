"""Resumable extension of the immutable 200-module sample to disjoint source ranges. No training or scoring roles."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip, json, re, sys, tarfile, time
from pathlib import Path
import subprocess as sp
from . import chain_batch as b
from .span_census import WORK, check, digest, immutable, private, require, reserve

s, seq = b.s, b.pilot.seq
DRIVER = "b6929930494b056e8d7ab9f6e7d53b640b11a99fc9fc2ce9fca8422b1f53b10f"
DRAW = 50
PRIOR = "e78bd7174b6a2793e246722e7ca3c29d89cddb9adcd0d17dd7b17641e73dba17"
LANES = 175
FIRST = 4


def select(keys, excluded, lane):
    require(
        FIRST <= lane < LANES
        and excluded <= keys
        and len(keys) == 8743
        and len(excluded) == 191
    )
    path = b.OUT / "module_readback1.json"
    require(s.f.sha(path) == PRIOR)
    prior = json.loads(path.read_bytes())
    require(
        prior["complete"] == 200
        and len(prior["receipts"]) == FIRST
        and not prior["uses"]
    )
    ordered = sorted(keys - excluded, key=lambda x: digest(["pc-module-v1", *x]))
    for j, h in enumerate(prior["receipts"]):
        f = b.OUT / f"module_draw{j}_1.json"
        require(
            s.f.sha(f) == h
            and json.loads(f.read_bytes())["selected"]
            == digest(ordered[j * DRAW : (j + 1) * DRAW])
        )
    # The four action-stratified pilot strata were not covered as full modules.
    ordered += sorted(excluded, key=lambda x: digest(["pc-module-v1", *x]))
    require(len(ordered) == len(set(ordered)) == 8743)
    result = ordered[lane * DRAW : (lane + 1) * DRAW]
    require(len(result) == min(DRAW, 8743 - lane * DRAW))
    return result


def inputs(lane):
    frame = b.OUT / "sequence_spans1.json"
    require(s.f.sha(frame) == b.pilot.c.FRAME)
    doc = json.loads(frame.read_bytes())
    require(
        doc["finished"]
        and not doc["uses"]
        and doc["implementation"] == s.f.sha(Path(seq.__file__))
    )
    require(s.f.sha(seq.SOURCE) == doc["lean"] == seq.PIN)
    sample = json.loads(
        private(WORK / ("sequences-" + doc["engine"]) / "selection").read_bytes()
    )
    require(digest(sample) == doc["selection"] and set(sample) == set(seq.CLASSES))
    excluded = {
        (blob, trace) for group in sample.values() for _, blob, trace, _ in group
    }
    data, sums = s.d.archive()
    files = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    tree = {}
    for path, (oid, blob, _) in s.d.inventory().items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        tree[blob, files[member]] = path, oid, member
    require(len(tree) == 8743)
    selected = select(set(tree), excluded, lane)
    parent = b.OUT / "parent_spans1.json"
    require(s.f.sha(parent) == doc["parent"] == seq.d.PARENT)
    ref = json.loads(parent.read_bytes())
    root = private(WORK / ("parents-" + ref["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == ref["commitment"])
    rows = {}
    needed = set(selected)
    for h in hashes:
        check()
        block = json.loads(private(root / h).read_bytes())
        require(
            digest(block) == h
            and not block["uses"]
            and block["engine"] == ref["engine"]
        )
        for blob, trace, actions in block["rows"]:
            if (blob, trace) in needed:
                require((blob, trace) not in rows)
                rows[blob, trace] = actions
    requests = []
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(seq.SOURCE)
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE) as proc, tarfile.open(
        fileobj=BytesIO(data), mode="r:"
    ) as tar:
        try:
            seq.fixture(proc)
            for key in selected:
                check()
                path, oid, member = tree[key]
                packed = tar.extractfile(member).read()
                require(sha256(packed).hexdigest() == key[1])
                item = json.loads(gzip.decompress(packed))
                require(item["file"] == path)
                if item["errors"] or not rows.get(key):
                    requests.append("trace_error" if item["errors"] else "no_binding")
                    continue
                raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
                require(sha256(raw).hexdigest() == key[0])
                actions = item["tactics"]
                ids = {
                    i
                    for kind, i in seq.scan(proc, raw, actions, rows[key], Counter())
                    if kind in ("closer", "nonfinal")
                }
                chosen = {
                    (v, end) for i, _, _, _, v, end, _, _ in rows[key] if i in ids
                }
                if not chosen:
                    requests.append("no_simple_block")
                    continue
                blocks = defaultdict(list)
                for i, _, _, _, v, end, o, e in rows[key]:
                    if (v, end) in chosen:
                        blocks[v, end].append([actions[i]["goals"], [o, e]])
                groups = []
                for v, end in sorted(chosen):
                    group = sorted(blocks[v, end], key=lambda x: x[1])
                    require(group[-1][1][1] == end)
                    groups.append(group)
                src = raw[: max(end for _, end in chosen)].decode() + "\n"
                requests.append([src, [path, groups]])
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    return selected, requests, len(set(selected) & excluded)


def run(lane):
    stop = time.monotonic() + 320
    s.room(8 << 20)
    require(s.f.sha(Path(b.__file__)) == DRIVER)
    cmd = b.command()
    engine = digest(
        [DRIVER, b.pilot.c.FRAME, s.f.sha(Path(__file__)), s.f.sha(s.a.LEAN), cmd]
    )
    selected, requests, excluded = inputs(lane)
    folder = WORK / ("module-range-" + engine + "-" + str(lane))
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    keys, matched = [], set()
    counts, steps, modules = Counter(), Counter(), Counter()
    cached = 0
    surfaces = []
    for key, req in zip(selected, requests, strict=True):
        check()
        if time.monotonic() >= stop:
            break
        k = digest([engine, key, req])
        if isinstance(req, str):
            modules[req] += 1
            keys.append(k)
        else:
            cursor = folder / k
            if cursor.exists():
                h = private(cursor).read_text()
                require(re.fullmatch("[0-9a-f]{64}", h))
                row = json.loads(private(folder / h).read_bytes())
                require(digest(row) == h and row["input"] == k)
                cached += 1
            else:
                hold = b.pilot.c.HOLD.search(req[0])
                results = (
                    ["directive_hold"] * len(req[1][1]) if hold else b.invoke(cmd, req)
                )
                check()
                row = dict(input=k, results=results)
                h = digest(row)
                immutable(folder / h, s.encode(row))
                immutable(cursor, h.encode())
            require(set(row["results"]) <= b.chain.OUTCOMES)
            keys.append(h)
            modules[
                "directive_hold" if "directive_hold" in row["results"] else "submitted"
            ] += 1
            raw = req[0].encode()
            for status, group in zip(row["results"], req[1][1], strict=True):
                counts[status] += 1
                steps[status] += len(group)
                if status == "match":
                    for step, (goal, (lo, hi)) in enumerate(group):
                        tactic = raw[lo:hi].decode()
                        uid = digest([goal, tactic])
                        matched.add(uid)
                        ok = (
                            s.f.goal(goal)
                            and "\n\n" not in goal
                            and s.f.formal(tactic.strip())
                            and len(tactic) <= 192
                            and s.f.clean(tactic) == tactic
                        )
                        surfaces.append(
                            [
                                key,
                                k,
                                h,
                                group[0][1][0],
                                len(group),
                                step,
                                lo,
                                hi,
                                uid,
                                ok,
                            ]
                        )
        print("verified", len(keys), flush=True)
        if counts["process_hold"] >= 3:
            break
    check()
    immutable(folder / ("pairs-" + digest(keys)), s.encode(sorted(matched)))
    immutable(folder / ("surfaces-" + digest(keys)), s.encode(surfaces))
    require(len(surfaces) == steps["match"])
    return dict(
        engine=engine,
        prior=PRIOR,
        surfaces=digest(surfaces),
        lexical_steps=sum(row[-1] for row in surfaces),
        implementation=s.f.sha(Path(__file__)),
        lane=lane,
        parent=b.pilot.c.FRAME,
        prior_sample_modules=excluded,
        selected=digest(selected),
        scheduled=len(selected),
        complete=len(keys),
        finished=len(keys) == len(selected),
        commitment=digest(keys),
        unique=len(matched),
        pairs=digest(sorted(matched)),
        counts=counts,
        steps=steps,
        modules=modules,
        cached=cached,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    lane, label = sys.argv[1:]
    require(
        lane.isdigit()
        and str(int(lane)) == lane
        and FIRST <= int(lane) < LANES
        and label.isdigit()
    )
    dest = b.OUT / f"module_range{lane}_{label}.json"
    require(not dest.exists())
    with reserve("pc_modulerange" + lane, 375, 1):
        check(375)
        immutable(
            dest, (json.dumps(run(int(lane)), sort_keys=True, indent=2) + "\n").encode()
        )
