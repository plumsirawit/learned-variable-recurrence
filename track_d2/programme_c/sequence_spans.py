"""Diagnostic frames for straight-line chains and controls. No eligibility grants."""

from bisect import bisect_left
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip, json, sys, tarfile, time
from pathlib import Path
import subprocess as sp
from . import span_census as s, direct_actions as d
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

SOURCE = Path(__file__).with_name("SequenceSpans.lean")
PIN = "5307eec8da930eafbd6f9898c07643968ecb78cc495bf90ce88cde7a0cc484d0"
CLASSES = ("closer", "nonfinal", "container", "inner")


def parse(proc, raw):
    proc.stdin.write(json.dumps(raw.decode(), ensure_ascii=False).encode() + b"\n")
    proc.stdin.flush()
    spans = defaultdict(list)
    for start, end, steps in json.loads(proc.stdout.readline()):
        require(0 <= start < end <= len(raw) and raw[start : start + 2] == b"by")
        prev = start
        for a, b, flag in steps:
            require(prev <= a < b <= end and type(flag) is bool)
            prev = b
        if steps and prev == end:
            spans[end].append((start, steps))
    return spans


def fixture(proc):
    raw = "theorem α : True → True := by\n  intro h\n  exact h\n".encode()
    [(start, seq)] = parse(proc, raw)[len(raw) - 1]
    require(
        [raw[a:b] for a, b, _ in seq] == [b"intro h", b"exact h"]
        and not any(t[2] for t in seq)
    )
    for tac in ["first | trivial | trivial", "try trivial", "skip <;> trivial"]:
        raw = ("example : True := by " + tac).encode()
        require(any(t[2] for _, steps in parse(proc, raw)[len(raw)] for t in steps))


def scan(proc, raw, actions, rows, counts):
    spans = parse(proc, raw)
    starts = d.offsets(raw, actions)
    groups = defaultdict(list)
    for i, l, u, n, v, end, o, e in rows:
        groups[v, end].append((o, e, i))
    counts["parents"] += len(groups)
    if starts is None:
        counts["offset_hold"] += len(groups)
        return []
    ordered = sorted(starts)
    result = []
    for (v, end), parts in groups.items():
        blocks = [
            seq
            for start, seq in spans[end]
            if start >= v + 2 and not raw[v + 2 : start].strip()
        ]
        if len(blocks) != 1:
            continue
        [seq] = blocks
        counts["by_parents"] += 1
        parts.sort()
        require(
            all(
                starts[i] == o and raw[o:e] == actions[i]["tactic"].encode()
                for o, e, i in parts
            )
        )
        if any(c for a, b, c in seq):
            counts["complex_parents"] += 1
            for a, b, c in seq:
                if c:
                    for o, e, i in parts:
                        if a <= o < e <= b:
                            result.append(
                                ("container" if (a, b) == (o, e) else "inner", i)
                            )
            continue
        if len(seq) > 1:
            counts["simple_multi_parents"] += 1
        if [(o, e) for o, e, i in parts] != [(a, b) for a, b, c in seq]:
            continue
        if bisect_left(ordered, end) - bisect_left(ordered, v) != len(seq):
            continue
        if any(
            s.f.clean(actions[i]["tactic"]) != actions[i]["tactic"] for o, e, i in parts
        ):
            continue
        if len(seq) == 1:
            result.append(("closer", parts[0][2]))
        else:
            counts["aligned_multi_parents"] += 1
            counts["aligned_multi_steps"] += len(seq)
            result.extend(("nonfinal", i) for o, e, i in parts[:-1])
    require(len(result) == len({i for _, i in result}))
    return result


def chunk(proc, block, tree, tar):
    counts = Counter()
    samples = defaultdict(list)
    for blob, trace, rows in block["rows"]:
        if not rows:
            continue
        check()
        path, oid, member = tree[blob, trace]
        z = tar.extractfile(member).read()
        require(sha256(z).hexdigest() == trace)
        doc = json.loads(gzip.decompress(z))
        require(doc["file"] == path and not doc["errors"])
        raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
        require(sha256(raw).hexdigest() == blob)
        counts["actions"] += len(rows)
        for kind, i in scan(proc, raw, doc["tactics"], rows, counts):
            counts[kind] += 1
            samples[kind].append(
                [digest(["pc-strata-v1", kind, blob, trace, i]), blob, trace, i]
            )
    return dict(counts=counts, samples={k: sorted(samples[k])[:50] for k in CLASSES})


def run():
    stop = time.monotonic() + 285
    s.room(32 << 20)
    receipt = REPORTS / "programme_c/parent_spans1.json"
    require(s.f.sha(receipt) == d.PARENT and s.f.sha(SOURCE) == PIN)
    parent = json.loads(receipt.read_bytes())
    root = private(WORK / ("parents-" + parent["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == parent["commitment"])
    data, sums = s.d.archive()
    files = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    tree = {}
    for path, (oid, blob, _) in s.d.inventory().items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        tree[blob, files[member]] = path, oid, member
    require(len(tree) == 8743)
    engine = digest(
        [
            PIN,
            d.PARENT,
            s.d.ARCHIVE,
            s.d.SOURCE,
            s.f.sha(Path(__file__)),
            s.f.sha(Path(d.__file__)),
        ]
    )
    folder = WORK / ("sequences-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(SOURCE)
    counts = Counter()
    samples = defaultdict(list)
    chunks = []
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE) as proc, tarfile.open(
        fileobj=BytesIO(data), mode="r:"
    ) as tar:
        try:
            fixture(proc)
            print("controls passed", flush=True)
            for h in hashes:
                check()
                if time.monotonic() >= stop:
                    break
                block = json.loads(private(root / h).read_bytes())
                require(digest(block) == h and not block["uses"])
                cursor = folder / h
                if cursor.exists():
                    k = private(cursor).read_text()
                    require(len(k) == 64 and all(c in "0123456789abcdef" for c in k))
                    row = json.loads(private(folder / k).read_bytes())
                else:
                    row = dict(engine=engine, parent=h, **chunk(proc, block, tree, tar))
                    k = digest(row)
                    immutable(folder / k, s.encode(row))
                    immutable(cursor, k.encode())
                require(
                    digest(row) == k and row["parent"] == h and row["engine"] == engine
                )
                require(
                    row["counts"].get("actions", 0) == block["counts"].get("agree", 0)
                )
                counts.update(row["counts"])
                for kind, items in row["samples"].items():
                    samples[kind].extend(items)
                chunks.append(k)
                print("complete", len(chunks), flush=True)
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    check()
    final = len(chunks) == len(hashes)
    selection = {}
    if final:
        require(counts["actions"] == 266040 and counts["parents"] == 78329)
        selection = {k: sorted(samples[k])[:50] for k in CLASSES}
        immutable(folder / "selection", s.encode(selection))
    return dict(
        engine=engine,
        parent=d.PARENT,
        lean=PIN,
        implementation=s.f.sha(Path(__file__)),
        counts=counts,
        finished=final,
        chunks=len(chunks),
        commitment=digest(chunks),
        selected={k: len(v) for k, v in selection.items()},
        selection=digest(selection) if final else None,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("sequence_spans" + label + ".json")
    require(not dest.exists())
    with reserve("pc_sequences", 345, 2):
        check(345)
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
