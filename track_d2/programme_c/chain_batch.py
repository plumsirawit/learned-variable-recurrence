"""Paired replay of the frozen nonfinal draw plus earlier complete simple blocks."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip, json, re, sys, tarfile, time
from pathlib import Path
import subprocess as sp
from . import control_sample as pilot, chain_sample as chain, span_census as s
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

REFERENCE = "9dda55fd4678e945b5f35b94b96fc7f9824deaa25b5c436cef8e79d7591a642c"
SELECTOR = "09ea815e29ddaa76c62086e4dc85b61cd6340775777abd5d55641174c84821d3"
MAIN = Path(__file__).with_name("ChainBatchMain.lean.inc")
PIN = "2dc9da00e96ccc77f1880939dc61e4c3e322d3ce05437a9c1bf161800980df1d"
OUT = REPORTS / "programme_c"


def command():
    require(s.f.sha(Path(pilot.__file__)) == SELECTOR and s.f.sha(MAIN) == PIN)
    cmd = pilot.command("container")
    head, tail = chain.SOURCE.read_text().split("private def checkChain")
    body = tail.split("  let mut firstHit", 1)[1].split("unsafe def main")[0]
    code = (
        head
        + "private def replayBlock (src : String) (trees : PersistentArray InfoTree) (queries : Array Query) : IO String := do\n  let mut firstHit"
        + body.replace("state.commandState.infoState.trees", "trees")
        + MAIN.read_text()
    ).encode()
    source = WORK / ("ChainBatch-" + sha256(code).hexdigest() + ".lean")
    immutable(source, code)
    cmd[cmd.index(str(chain.SOURCE))] = str(source)
    cmd[cmd.index("--cpu=18")] = "--cpu=25"
    return cmd


def invoke(cmd, req):
    check(28)
    n = len(req[1][1])
    try:
        p = sp.run(cmd, input=s.encode(req) + b"\n", capture_output=True, timeout=25)
    except sp.TimeoutExpired:
        return ["timeout"] * n
    if p.returncode or p.stderr:
        return ["process_hold"] * n
    result = json.loads(p.stdout)
    require(
        isinstance(result, list) and len(result) == n and set(result) <= chain.OUTCOMES
    )
    return result


def controls(cmd):
    src = "example : True → True := by\n  intro h\n  exact h\nexample : True := by trivial\n"
    raw = src.encode()
    a, b, c = map(raw.index, (b"intro", b"exact", b"trivial"))
    first = ["⊢ True → True", [a, a + 7]]
    second = ["h : True\n⊢ True", [b, b + 7]]
    third = ["⊢ True", [c, c + 7]]
    result = invoke(
        cmd,
        [
            src,
            [
                "Sample.lean",
                [
                    [first, second],
                    [first],
                    [second, first],
                    [first, ["⊢ False", second[1]]],
                    [third],
                ],
            ],
        ],
    )
    print("controls", *result, flush=True)
    require(result == ["match", "recorded_open", "continuation", "trace", "match"])
    return result


def baseline():
    path = OUT / "chain_sample1.json"
    require(s.f.sha(path) == REFERENCE)
    ref = json.loads(path.read_bytes())
    require(
        ref["implementation"] == pilot.CHAIN and ref["finished"] and not ref["uses"]
    )
    folder = private(WORK / ("chains-" + ref["engine"]))
    keys = []
    refs = defaultdict(dict)
    longest = {}
    for rank, req in chain.requests():
        k = digest([ref["engine"], req])
        h = private(folder / k).read_text()
        require(re.fullmatch("[0-9a-f]{64}", h))
        row = json.loads(private(folder / h).read_bytes())
        require(digest(row) == h and row["input"] == k)
        keys.append([rank, h])
        src, (path, queries) = req
        require(not pilot.c.HOLD.search(src))
        cut = queries[-1][1][1]
        require(cut not in refs[path] and len(src.encode()) == cut + 1)
        refs[path][cut] = [queries, row["result"]]
        if len(src) > len(longest.get(path, "")):
            longest[path] = src
    require(
        digest(keys) == ref["commitment"] and len(keys) == 50 and len(longest) == 49
    )
    return refs, longest


def batches():
    refs, longest = baseline()
    _, bindings = pilot.selection("nonfinal")
    data, sums = s.d.archive()
    hashes = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    tree = s.d.inventory()
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(pilot.seq.SOURCE)
    out = []
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE) as proc, tarfile.open(
        fileobj=BytesIO(data), mode="r:"
    ) as tar:
        try:
            pilot.seq.fixture(proc)
            for path, src in longest.items():
                check()
                oid, blob, _ = tree[path]
                raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
                require(
                    sha256(raw).hexdigest() == blob
                    and src.encode() == raw[: max(refs[path])] + b"\n"
                )
                member = "traces/" + path.replace("/", "__") + ".json.gz"
                packed = tar.extractfile(member).read()
                trace = hashes[member]
                require(sha256(packed).hexdigest() == trace)
                doc = json.loads(gzip.decompress(packed))
                require(doc["file"] == path and not doc["errors"])
                rows = bindings[blob, trace]
                actions = doc["tactics"]
                ids = {
                    i
                    for kind, i in pilot.seq.scan(proc, raw, actions, rows, Counter())
                    if kind in ("closer", "nonfinal")
                }
                chosen = {
                    (v, end)
                    for i, l, u, n, v, end, o, e in rows
                    if i in ids and end <= max(refs[path])
                }
                blocks = defaultdict(list)
                for i, l, u, n, v, end, o, e in rows:
                    if (v, end) in chosen:
                        blocks[end].append([actions[i]["goals"], [o, e]])
                queries = []
                expected = []
                require(refs[path].keys() <= blocks.keys())
                for end in sorted(blocks):
                    group = sorted(blocks[end], key=lambda a: a[1])
                    require(group[-1][1][1] == end)
                    queries.append(group)
                    if end in refs[path]:
                        anchor, status = refs[path][end]
                        require(anchor == group)
                        expected.append(status)
                    else:
                        expected.append(None)
                out.append(([src, [path, queries]], expected))
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    return out


def run():
    end = time.monotonic() + 320
    s.room(8 << 20)
    cmd = command()
    engine = digest(
        [REFERENCE, SELECTOR, PIN, s.f.sha(Path(__file__)), s.f.sha(s.a.LEAN), cmd]
    )
    folder = WORK / ("chainbatch-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    keys = []
    outcomes = Counter()
    agreement = Counter()
    steps = Counter()
    errors = cached = 0
    for req, expected in batches():
        check()
        if time.monotonic() >= end:
            break
        k = digest([engine, req, expected])
        cursor = folder / k
        if cursor.exists():
            h = private(cursor).read_text()
            require(re.fullmatch("[0-9a-f]{64}", h))
            row = json.loads(private(folder / h).read_bytes())
            require(digest(row) == h and row["input"] == k)
            cached += 1
        else:
            row = dict(input=k, results=invoke(cmd, req))
            check()
            h = digest(row)
            immutable(folder / h, s.encode(row))
            immutable(cursor, h.encode())
        require(set(row["results"]) <= chain.OUTCOMES)
        keys.append(h)
        for result, prior, group in zip(
            row["results"], expected, req[1][1], strict=True
        ):
            label = (
                "anchor"
                if prior is not None
                else ("single" if len(group) == 1 else "multi")
            )
            outcomes[label + "_" + result] += 1
            steps[label + "_" + result] += len(group)
            if prior is not None:
                agreement["same" if result == prior else "changed"] += 1
        print("verified", len(keys), flush=True)
        errors += int("process_hold" in row["results"])
        if errors >= 3 or agreement["changed"]:
            break
    check()
    return dict(
        engine=engine,
        implementation=s.f.sha(Path(__file__)),
        parent=REFERENCE,
        commitment=digest(keys),
        counts=outcomes,
        steps=steps,
        paired=agreement,
        cached=cached,
        scheduled=49,
        complete=len(keys),
        finished=len(keys) == 49,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = OUT / ("chain_batch" + label + ".json")
    require(not dest.exists())
    with reserve("pc_chainbatch", 375, 2):
        check(375)
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
