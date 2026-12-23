"""Resumable diagnostic span index. No evaluation or model roles."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip, json, sys, tarfile, time
from pathlib import Path
import subprocess as sp
from . import action_spans as a, trace_delivery as d, full_tree as f
from .limits import check, room, WORK
from ..cpu_budget import reserve, require, REPORTS
from ..custody_return import immutable
from ..custody_run import private


def encode(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":")).encode()


def digest(v):
    return sha256(encode(v)).hexdigest()


def census():
    deadline = time.monotonic() + 330
    room(128 << 20)
    tree = d.inventory()
    data, sums = d.archive()
    hashes = {k: h for h, k in (s.split("  ", 1) for s in sums.decode().splitlines())}
    paths = sorted(tree, key=lambda p: sha256(("pc-span-v1/" + p).encode()).digest())
    engine = digest(
        [
            d.SOURCE,
            d.ARCHIVE,
            a.PIN,
            f.sha(Path(a.__file__)),
            f.sha(Path(__file__)),
            f.sha(Path(f.__file__)),
        ]
    )
    folder = WORK / ("span-index-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    rows = defaultdict(Counter)
    errors = skips = complete = 0
    chunks = []
    pilot = REPORTS / "programme_c/action_spans2.json"
    require(
        f.sha(pilot)
        == "b11e8dd0c51f4ee06bf455a9eefa2ddd5e2227eca706329e3628b3cb5c9027a9"
    )
    with sp.Popen(a.command(), stdin=sp.PIPE, stdout=sp.PIPE) as proc, tarfile.open(
        fileobj=BytesIO(data), mode="r:"
    ) as tar:
        try:
            a.synthetic(proc)
            for begin in range(0, len(paths), 128):
                check()
                if time.monotonic() >= deadline:
                    break
                batch = paths[begin : begin + 128]
                target = folder / str(begin)
                if target.exists():
                    key = private(target).read_text()
                    require(
                        len(key) == 64 and all(c in "0123456789abcdef" for c in key)
                    )
                    block = json.loads(private(folder / key).read_bytes())
                    require(digest(block) == key)
                else:
                    counts = defaultdict(Counter)
                    failed = held = 0
                    members = []
                    for path in batch:
                        check()
                        name = "traces/" + path.replace("/", "__") + ".json.gz"
                        blob = tar.extractfile(name).read()
                        require(sha256(blob).hexdigest() == hashes[name])
                        doc = json.loads(gzip.decompress(blob))
                        require(doc["file"] == path)
                        oid, h, _ = tree[path]
                        bindings = []
                        if doc["errors"]:
                            held += 1
                        else:
                            raw = f.git(f.SOURCE, "cat-file", "blob", oid)
                            require(sha256(raw).hexdigest() == h)
                            failed += a.audit(proc, doc, raw.decode(), counts, bindings)
                        members.append([h, hashes[name], bindings])
                    block = dict(
                        engine=engine,
                        begin=begin,
                        paths=digest(batch),
                        members=members,
                        skipped=held,
                        errors=failed,
                        counts=counts,
                        uses=[],
                    )
                    key = digest(block)
                    immutable(folder / key, encode(block))
                    immutable(target, key.encode())
                require(
                    block["engine"] == engine
                    and block["begin"] == begin
                    and block["paths"] == digest(batch)
                    and len(block["members"]) == len(batch)
                    and not block["uses"]
                )
                for group, n in block["counts"].items():
                    rows[group].update(n)
                errors += block["errors"]
                skips += block["skipped"]
                complete += len(batch)
                chunks.append(key)
                if complete == 256:
                    require(rows == json.loads(pilot.read_bytes())["counts"])
                print("verified", complete, flush=True)
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    check()
    done = complete == len(paths)
    if done:
        require(
            rows["preliminary"]["rows"] == 410484
            and skips == 124
            and sum(x["rows"] for x in rows.values()) == 542686
        )
    return dict(
        engine=engine,
        commitment=digest(chunks),
        chunks=len(chunks),
        complete=complete,
        finished=done,
        errors=errors,
        skipped=skips,
        counts=rows,
        grants=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = REPORTS / "programme_c" / ("span_census" + label + ".json")
    require(not target.exists())
    with reserve("pc_spancensus", 400, 2):
        check(400)
        result = census()
        immutable(
            target, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        )
