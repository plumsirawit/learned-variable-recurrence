"""Fixed control samples. A local replay can never certify branch commitment."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip, json, re, sys, tarfile, time
from pathlib import Path
import subprocess as sp
from . import chain_sample as chain, span_census as s, sequence_spans as seq
from .span_census import (
    WORK,
    REPORTS,
    check,
    digest,
    immutable,
    private,
    require,
    reserve,
)

c = chain.c
single = c.replay
CLASSES = ("container", "inner")
CHAIN = "fbc028cff45dec9e6684ffff91b9703ff110287772af0ba0e4f0e924a7d66e0e"
SINGLE = "d5bcbfeb1126370b9980426f8cd9655970d65257d69c6f7f57cca1897c3920fd"


def command(kind):
    require(kind in CLASSES and s.f.sha(Path(chain.__file__)) == CHAIN)
    require(
        s.f.sha(Path(c.__file__)) == SINGLE
        and s.f.sha(Path(single.__file__)) == c.DRIVER
    )
    cmd = chain.command()
    if kind == "inner":
        require(s.f.sha(single.LEAN) == single.PIN)
        cmd[cmd.index(str(chain.SOURCE))] = str(single.LEAN)
    return cmd


def controls():
    whole = command("container")
    part = command("inner")
    for inner, expected in [("exact 0", "error"), ("exact h", "match")]:
        step = f"first | ({inner}; fail) | exact h"
        text = "example (h : True) : True := by " + step + "\n"
        goal = "h : True\n⊢ True"
        i = text.index(inner)
        require(
            chain.invoke(
                whole,
                [text, ["Sample.lean", [[goal, [text.index(step), len(text) - 1]]]]],
            )
            == "match"
        )
        require(
            single.invoke(part, text, "Sample.lean", goal, i, i + len(inner))
            == expected
        )


def selection(kind):
    path = REPORTS / "programme_c/sequence_spans1.json"
    require(s.f.sha(path) == c.FRAME)
    frame = json.loads(path.read_bytes())
    require(
        frame["finished"]
        and not frame["uses"]
        and frame["implementation"] == s.f.sha(Path(seq.__file__))
    )
    require(s.f.sha(seq.SOURCE) == frame["lean"] == seq.PIN)
    sample = json.loads(
        private(WORK / ("sequences-" + frame["engine"]) / "selection").read_bytes()
    )
    require(digest(sample) == frame["selection"] and len(sample[kind]) == 50)
    path = REPORTS / "programme_c/parent_spans1.json"
    require(s.f.sha(path) == frame["parent"])
    doc = json.loads(path.read_bytes())
    root = private(WORK / ("parents-" + doc["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == doc["commitment"])
    needed = {(blob, trace) for _, blob, trace, _ in sample[kind]}
    bindings = {}
    for h in hashes:
        check()
        block = json.loads(private(root / h).read_bytes())
        require(digest(block) == h and not block["uses"])
        for blob, trace, rows in block["rows"]:
            if (blob, trace) in needed:
                require((blob, trace) not in bindings)
                bindings[blob, trace] = rows
    require(needed == bindings.keys())
    return sample[kind], bindings


def build(proc, kind, i, raw, rows, actions):
    [(v, end, lo, hi)] = [(v, end, o, e) for j, l, u, n, v, end, o, e in rows if i == j]
    parts = defaultdict(list)
    for j, l, u, n, a, b, o, e in rows:
        if (a, b) == (v, end):
            parts[o, e].append(j)
    [steps] = [
        steps
        for start, steps in seq.parse(proc, raw)[end]
        if start >= v + 2 and not raw[v + 2 : start].strip()
    ]
    [(a, b)] = [(a, b) for a, b, flag in steps if flag and a <= lo < hi <= b]
    require(((lo, hi) == (a, b)) == (kind == "container"))
    offsets = single.offsets(raw, actions)
    require(offsets is not None)
    queries = []
    # Only the enclosing-action class can use the complete top-level chain.
    spans = [(lo, hi)] if kind == "inner" else [(x, y) for x, y, _ in steps]
    for x, y in spans:
        if not parts[x, y]:
            return "alignment_hold", None
        if len(parts[x, y]) != 1:
            return "ambiguous_hold", None
        [j] = parts[x, y]
        row = actions[j]
        require(offsets[j] == x and raw[x:y] == row["tactic"].encode())
        if s.f.clean(row["tactic"]) != row["tactic"]:
            return "cleaning_hold", None
        queries.append([row["goals"], [x, y]])
    src = raw[:end].decode() + "\n"
    if c.HOLD.search(src):
        return "directive_hold", None
    return "", (src, queries)


def requests(kind):
    sample, bindings = selection(kind)
    data, sums = s.d.archive()
    names = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    tree = {}
    for path, (oid, blob, _) in s.d.inventory().items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        tree[blob, names[member]] = path, oid, member
    require(len(tree) == 8743)
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(seq.SOURCE)
    out = []
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE) as proc, tarfile.open(
        fileobj=BytesIO(data), mode="r:"
    ) as tar:
        try:
            seq.fixture(proc)
            for rank, blob, trace, i in sample:
                check()
                require(rank == digest(["pc-strata-v1", kind, blob, trace, i]))
                path, oid, member = tree[blob, trace]
                packed = tar.extractfile(member).read()
                require(sha256(packed).hexdigest() == trace)
                doc = json.loads(gzip.decompress(packed))
                require(doc["file"] == path and not doc["errors"])
                raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
                require(sha256(raw).hexdigest() == blob)
                hold, req = build(
                    proc, kind, i, raw, bindings[blob, trace], doc["tactics"]
                )
                out.append((rank, path, hold, req))
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    return out


def run(kind):
    end = time.monotonic() + 325
    s.room(4 << 20)
    cmd = command(kind)
    engine = digest(
        [
            kind,
            c.FRAME,
            CHAIN,
            SINGLE,
            c.DRIVER,
            seq.PIN,
            chain.PIN,
            single.PIN,
            s.f.sha(Path(__file__)),
            s.f.sha(s.a.LEAN),
            cmd,
        ]
    )
    folder = WORK / ("controls-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    counts = Counter()
    observations = []
    modules = set()
    cached = 0
    for rank, path, hold, req in requests(kind):
        check()
        if time.monotonic() >= end:
            break
        modules.add(path)
        k = digest([engine, path, hold, req, rank if hold else None])
        cursor = folder / k
        if cursor.exists():
            h = private(cursor).read_text()
            require(re.fullmatch("[0-9a-f]{64}", h))
            row = json.loads(private(folder / h).read_bytes())
            require(digest(row) == h and row["input"] == k)
            cached += 1
        else:
            if hold:
                result = hold
            else:
                src, queries = req
                if kind == "container":
                    result = chain.invoke(cmd, [src, [path, queries]])
                else:
                    [(goal, (lo, hi))] = queries
                    result = single.invoke(cmd, src, path, goal, lo, hi)
            check()
            row = dict(input=k, result=result)
            h = digest(row)
            immutable(folder / h, s.encode(row))
            immutable(cursor, h.encode())
        result = row["result"]
        require(
            result
            in chain.OUTCOMES
            | single.RESULTS
            | {"alignment_hold", "ambiguous_hold", "cleaning_hold"}
        )
        require(not hold or result == hold)
        counts["local_" + result if kind == "inner" and not hold else result] += 1
        observations.append([rank, h])
        print("verified", len(observations), flush=True)
        require(counts["process_hold"] + counts["local_process_hold"] < 3)
    check()
    return dict(
        engine=engine,
        implementation=s.f.sha(Path(__file__)),
        parent=c.FRAME,
        kind=kind,
        commitment=digest(observations),
        counts=counts,
        modules=len(modules),
        cached=cached,
        scheduled=50,
        complete=len(observations),
        finished=len(observations) == 50,
        inner_commitments_established=0,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    kind, label = sys.argv[1:]
    require(kind in CLASSES and label.isdigit())
    dest = REPORTS / "programme_c" / (kind + "_sample" + label + ".json")
    require(not dest.exists())
    with reserve("pc_" + kind + "sample", 375, 2):
        check(375)
        immutable(
            dest, (json.dumps(run(kind), sort_keys=True, indent=2) + "\n").encode()
        )
