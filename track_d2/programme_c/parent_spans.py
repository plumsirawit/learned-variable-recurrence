"""Join action coordinates with parsed declaration names and value bounds. Diagnostic only."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import gzip, json, sys, tarfile, time
from pathlib import Path
import subprocess as sp
from . import span_census as s, span_readback as r
from .span_census import (
    check,
    require,
    private,
    digest,
    immutable,
    WORK,
    REPORTS,
    reserve,
)

SOURCE = Path(__file__).with_name("ParentSpans.lean")
PIN = "d5bf1f1f472a2f19319d7b8c02a990241636c41e0c0c84446cfba54370806e0e"


def command():
    require(s.f.sha(SOURCE) == PIN)
    args = s.a.command()
    args[args.index(str(s.a.SOURCE))] = str(SOURCE)
    return args


def parse(proc, raw):
    proc.stdin.write(json.dumps(raw.decode(), ensure_ascii=False).encode() + b"\n")
    proc.stdin.flush()
    rows = json.loads(proc.stdout.readline())
    result = {}
    for lo, hi, n, v, end, name in rows:
        require(0 <= lo <= n < v < end <= hi <= len(raw) and (lo, hi) not in result)
        require(
            name and raw[n:v].startswith(name.encode()) and raw[v:end].startswith(b":=")
        )
        result[lo, hi] = (n, v, end, name)
    return result


def synthetic(proc):
    raw = (
        "theorem α : True := by trivial\nlemma β : True := by trivial\n"
        "def x : Nat := by exact 1\nexample : True := by trivial\n"
    ).encode()
    matches = parse(proc, raw)
    require([x[3] for x in matches.values()] == ["α", "β", "x"])
    require(not parse(proc, b"theorem broken : True := by ("))


def audit(proc, tar, tree, hashes, pairs, counts):
    results = []
    for path, (blob, trace, first), second in pairs:
        check()
        oid, h, _ = tree[path]
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        require(blob == h and hashes[member] == trace)
        rows = [
            (i, o, e, l, u, 1, err)
            for i, g, o, e, l, u, err, exact in first
            if g == "preliminary" and exact
        ]
        rows.extend(map(tuple, second))
        counts["modules"] += 1
        if not rows:
            continue
        data = tar.extractfile(member).read()
        require(sha256(data).hexdigest() == trace)
        doc = json.loads(gzip.decompress(data))
        require(not doc["errors"] and doc["file"] == path)
        raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
        require(sha256(raw).hexdigest() == blob)
        parsed = parse(proc, raw)
        bindings = []
        parents = set()
        for i, o, e, l, u, kind, err in sorted(rows):
            row = doc["tactics"][i]
            require(l <= o < e <= u and raw[o:e] == row["tactic"].encode())
            counts["actions"] += 1
            if (l, u) not in parsed:
                counts["unsupported"] += 1
                continue
            n, v, end, name = parsed[l, u]
            if not v + 2 <= o < e <= end:
                counts["outside_value"] += 1
                continue
            counts["named_value"] += 1
            if name != row["decl"]:
                counts["name_disagreement"] += 1
                continue
            if raw.count(b"\n", 0, n) + 1 != row["decl_line"]:
                counts["line_disagreement"] += 1
                continue
            counts["agree"] += 1
            counts["kind_" + str(kind)] += 1
            if not err:
                counts["agree_clean_file"] += 1
            bindings.append([i, l, u, n, v, end, o, e])
            parents.add((l, u))
        counts["parents"] += len(parents)
        results.append([blob, trace, bindings])
    return results


def run():
    deadline = time.monotonic() + 330
    s.room(128 << 20)
    tree = s.d.inventory()
    paths = sorted(tree, key=lambda p: sha256(("pc-span-v1/" + p).encode()).digest())
    old = r.indexes("span_census", "span-index", r.cmd.PRIOR)
    new = r.indexes("command_spans", "command-index", r.LAST)
    data, sums = s.d.archive()
    hashes = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    engine = digest(
        [
            PIN,
            s.f.sha(Path(__file__)),
            s.f.sha(Path(r.__file__)),
            s.d.SOURCE,
            s.d.ARCHIVE,
            r.LAST,
            r.cmd.PRIOR,
        ]
    )
    folder = WORK / ("parents-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    totals = Counter()
    chunks = []
    with sp.Popen(command(), stdin=sp.PIPE, stdout=sp.PIPE) as proc, tarfile.open(
        fileobj=BytesIO(data), mode="r:"
    ) as tar:
        try:
            synthetic(proc)
            for (start, h, a), (j, k, b) in zip(old, new, strict=True):
                check()
                if time.monotonic() >= deadline:
                    break
                batch = paths[start : start + 128]
                require(
                    start == j == a["begin"]
                    and b["parent"] == h
                    and a["paths"] == digest(batch)
                )
                target = folder / str(start)
                if target.exists():
                    key = private(target).read_text()
                    require(
                        len(key) == 64 and all(c in "0123456789abcdef" for c in key)
                    )
                    block = json.loads(private(folder / key).read_bytes())
                else:
                    counts = Counter()
                    rows = audit(
                        proc,
                        tar,
                        tree,
                        hashes,
                        zip(batch, a["members"], b["bindings"], strict=True),
                        counts,
                    )
                    block = dict(
                        engine=engine, inputs=[h, k], counts=counts, rows=rows, uses=[]
                    )
                    key = digest(block)
                    immutable(folder / key, s.encode(block))
                    immutable(target, key.encode())
                require(
                    digest(block) == key
                    and block["engine"] == engine
                    and block["inputs"] == [h, k]
                    and not block["uses"]
                )
                totals.update(block["counts"])
                chunks.append(key)
                print("verified", totals["modules"], flush=True)
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    check()
    done = totals["modules"] == 8743
    if done:
        require(totals["actions"] == 329274)
    require(
        totals["named_value"]
        == sum(totals[k] for k in ("name_disagreement", "line_disagreement", "agree"))
    )
    return dict(
        engine=engine,
        counts=totals,
        commitment=digest(chunks),
        complete=totals["modules"],
        finished=done,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = REPORTS / "programme_c" / ("parent_spans" + label + ".json")
    require(not target.exists())
    with reserve("pc_parentspans", 400, 2):
        check(400)
        immutable(target, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
