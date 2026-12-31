"""Pinned nonfinal draw. Replay each full sequence through all ordered continuations."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import gzip, json, re, sys, tarfile, time
from pathlib import Path
import subprocess as sp
from . import closer_sample as c, span_census as s, sequence_spans as seq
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

SOURCE = Path(__file__).with_name("ChainReplay.lean")
PIN = "0d003cb18642a7935d827390dbad69ed4a313b1d35eaaa646e02f110200a794b"
OUTCOMES = set(
    "prefix_error node trace continuation parse recorded_open unsupported error replay_pre replay_post open incomplete expression_differs match timeout process_hold directive_hold".split()
)


def command():
    require(s.f.sha(SOURCE) == PIN)
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(SOURCE)
    cmd[cmd.index("--cpu=400")] = "--cpu=18"
    return cmd


def invoke(cmd, req):
    check(20)
    try:
        p = sp.run(cmd, input=s.encode(req) + b"\n", capture_output=True, timeout=18)
    except sp.TimeoutExpired:
        return "timeout"
    if (
        p.returncode
        or p.stderr
        or p.stdout not in {k.encode() + b"\n" for k in OUTCOMES}
    ):
        return "process_hold"
    return p.stdout.decode().strip()


def controls(cmd):
    src = "example : True → True := by\n  intro h\n  exact h\n"
    raw = src.encode()
    lo, hi = raw.index(b"intro"), raw.index(b"exact")
    first = ["⊢ True → True", [lo, lo + 7]]
    second = ["h : True\n⊢ True", [hi, hi + 7]]
    out = [
        invoke(cmd, [src, ["Sample.lean", q]])
        for q in (
            [first, second],
            [first, ["⊢ False", second[1]]],
            [first],
            [second, first],
        )
    ]
    print("controls", *out, flush=True)
    require(out == ["match", "trace", "recorded_open", "continuation"])
    return out


def requests():
    path = REPORTS / "programme_c/sequence_spans1.json"
    require(s.f.sha(path) == c.FRAME)
    frame = json.loads(path.read_bytes())
    require(
        frame["finished"]
        and not frame["uses"]
        and frame["implementation"] == s.f.sha(Path(seq.__file__))
    )
    sample = json.loads(
        private(WORK / ("sequences-" + frame["engine"]) / "selection").read_bytes()
    )
    require(digest(sample) == frame["selection"] and len(sample["nonfinal"]) == 50)
    path = REPORTS / "programme_c/parent_spans1.json"
    require(s.f.sha(path) == frame["parent"])
    doc = json.loads(path.read_bytes())
    root = private(WORK / ("parents-" + doc["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == doc["commitment"])
    needed = {(blob, trace) for _, blob, trace, _ in sample["nonfinal"]}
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
    data, sums = s.d.archive()
    names = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    tree = {}
    for path, (oid, blob, _) in s.d.inventory().items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        tree[blob, names[member]] = path, oid, member
    require(len(tree) == 8743)
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for rank, blob, trace, i in sample["nonfinal"]:
            check()
            require(rank == digest(["pc-strata-v1", "nonfinal", blob, trace, i]))
            path, oid, member = tree[blob, trace]
            packed = tar.extractfile(member).read()
            require(sha256(packed).hexdigest() == trace)
            doc = json.loads(gzip.decompress(packed))
            require(doc["file"] == path and not doc["errors"])
            raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
            require(sha256(raw).hexdigest() == blob)
            rows = bindings[blob, trace]
            [(v, end)] = [(v, end) for j, l, u, n, v, end, o, e in rows if i == j]
            parts = sorted(
                (o, e, j) for j, l, u, n, a, b, o, e in rows if (a, b) == (v, end)
            )
            actions = doc["tactics"]
            offsets = c.replay.offsets(raw, actions)
            require(
                offsets is not None
                and sorted(o for o in offsets if v <= o < end)
                == [o for o, e, j in parts]
            )
            require(parts[-1][1] == end and i in [j for o, e, j in parts[:-1]])
            queries = []
            for o, e, j in parts:
                row = actions[j]
                require(
                    offsets[j] == o
                    and raw[o:e] == row["tactic"].encode()
                    and s.f.clean(row["tactic"]) == row["tactic"]
                )
                queries.append([row["goals"], [o, e]])
            yield rank, [raw[:end].decode() + "\n", [path, queries]]


def run():
    end = time.monotonic() + 325
    s.room(4 << 20)
    cmd = command()
    require(
        s.f.sha(Path(c.__file__))
        == "d5bcbfeb1126370b9980426f8cd9655970d65257d69c6f7f57cca1897c3920fd"
    )
    engine = digest([c.FRAME, PIN, s.f.sha(Path(__file__)), s.f.sha(s.a.LEAN), cmd])
    folder = WORK / ("chains-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    counts = Counter()
    observations = []
    modules = set()
    unique = {}
    cached = 0
    for rank, req in requests():
        if time.monotonic() >= end:
            break
        modules.add(req[1][0])
        k = digest([engine, req])
        cursor = folder / k
        if cursor.exists():
            h = private(cursor).read_text()
            require(re.fullmatch("[0-9a-f]{64}", h))
            row = json.loads(private(folder / h).read_bytes())
            require(digest(row) == h and row["input"] == k)
            cached += 1
        else:
            result = "directive_hold" if c.HOLD.search(req[0]) else invoke(cmd, req)
            check()
            row = dict(input=k, result=result)
            h = digest(row)
            immutable(folder / h, s.encode(row))
            immutable(cursor, h.encode())
        require(row["result"] in OUTCOMES)
        counts[row["result"]] += 1
        unique[k] = (row["result"], len(req[1][1]))
        observations.append([rank, h])
        print("verified", len(observations), flush=True)
        require(counts["process_hold"] < 3)
    check()
    return dict(
        engine=engine,
        implementation=s.f.sha(Path(__file__)),
        parent=c.FRAME,
        lean=PIN,
        commitment=digest(observations),
        counts=counts,
        modules=len(modules),
        blocks=len(unique),
        matched_steps=sum(n for result, n in unique.values() if result == "match"),
        block_steps=sum(n for _, n in unique.values()),
        cached=cached,
        scheduled=50,
        complete=len(observations),
        finished=len(observations) == 50,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("chain_sample" + label + ".json")
    require(not dest.exists())
    with reserve("pc_chainsample", 375, 2):
        check(375)
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
