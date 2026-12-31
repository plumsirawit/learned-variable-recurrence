"""Replay earlier direct closers in the exact prefixes of the 16 single checks."""

from collections import Counter
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tarfile
import time

from . import direct_replay as single, direct_actions as selector, span_census as s
from .span_census import (
    check,
    digest,
    immutable,
    private,
    require,
    reserve,
    WORK,
    REPORTS,
)

REFERENCE = "d8d50dd5767d2a3091c1069c1992ef8339710b5a6a8452c4db4ca8a8d874fb2b"
SUFFIX = Path(__file__).with_name("BatchMain.lean.inc")
PIN = "76e690bdabb3a2da9b3f6fcba2a0bd1e918dacdf32d03b5e1008f12f8ce0be4e"
OUT = REPORTS / "programme_c"


def read(path, h):
    require(s.f.sha(path) == h)
    return json.loads(path.read_bytes())


def batches():
    ref = read(OUT / "direct_replay1.json", REFERENCE)
    require(
        ref["counts"] == {"match": 16}
        and s.f.sha(Path(single.__file__)) == ref["implementation"]
    )
    sample = read(OUT / "direct_actions1.json", ref["parent"])
    require(s.f.sha(Path(selector.__file__)) == sample["implementation"])
    key = sample["commitment"]
    selected = json.loads(private(WORK / ("direct-" + key)).read_bytes())
    require(digest(selected) == key and len(selected) == 16)
    parent = read(OUT / "parent_spans1.json", sample["parent"])
    root = private(WORK / ("parents-" + parent["engine"]))
    hashes = [private(root / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == parent["commitment"])
    needed = {(blob, trace) for _, blob, trace, _ in selected}
    bindings = {}
    for h in hashes:
        check()
        block = json.loads(private(root / h).read_bytes())
        require(digest(block) == h and not block["uses"])
        for blob, trace, rows in block["rows"]:
            if (blob, trace) in needed:
                require((blob, trace) not in bindings)
                bindings[blob, trace] = rows
    require(len(bindings) == 16)
    data, _ = s.d.archive()
    tree = s.d.inventory()
    inputs = []
    baseline = []
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for req, (_, blob, trace, i) in zip(single.requests(), selected, strict=True):
            src, path, goal, lo, hi = req
            oid, h, _ = tree[path]
            raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
            packed = tar.extractfile(
                "traces/" + path.replace("/", "__") + ".json.gz"
            ).read()
            require(
                sha256(raw).hexdigest() == h == blob
                and sha256(packed).hexdigest() == trace
            )
            require(src.encode() == raw[:hi] + b"\n")
            actions = json.loads(gzip.decompress(packed))["tactics"]
            ids = set(selector.scan(raw, actions, bindings[blob, trace], Counter()))
            queries = sorted(
                (e, o, actions[j]["goals"])
                for j, *_, o, e in bindings[blob, trace]
                if j in ids and e <= hi
            )
            require(
                queries[-1] == (hi, lo, goal)
                and len({e for e, _, _ in queries}) == len(queries)
            )
            inputs.append([src, [path, [[g, [o, e]] for e, o, g in queries]]])
            baseline.append(
                digest(dict(input=digest([ref["engine"], req]), result="match"))
            )
    # Only the exact 16 previously checked prefix payloads can reach the verifier.
    require(digest(baseline) == ref["commitment"])
    return inputs


def invoke(cmd, request):
    check(23)
    n = len(request[1][1])
    try:
        p = sp.run(
            cmd, input=s.encode(request) + b"\n", capture_output=True, timeout=21
        )
    except sp.TimeoutExpired:
        return ["timeout"] * n
    if p.returncode or p.stderr:
        return ["process_hold"] * n
    values = json.loads(p.stdout)
    require(
        isinstance(values, list) and len(values) == n and set(values) <= single.RESULTS
    )
    return values


def run():
    deadline = time.monotonic() + 148
    s.room(8 << 20)
    require(s.f.sha(single.LEAN) == single.PIN and s.f.sha(SUFFIX) == PIN)
    code = single.LEAN.read_bytes().split(b"unsafe def main :")[0] + SUFFIX.read_bytes()
    source = WORK / ("Batch-" + sha256(code).hexdigest() + ".lean")
    immutable(source, code)
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(source)
    cmd[cmd.index("--cpu=400")] = "--cpu=21"
    engine = digest(
        [REFERENCE, s.f.sha(Path(__file__)), s.f.sha(source), s.f.sha(s.a.LEAN), cmd]
    )
    demo = "example : True := by exact True.intro\n"
    span = [demo.index("exact"), len(demo) - 1]
    controls = invoke(
        cmd, [demo, ["Sample.lean", [["⊢ True", span], ["⊢ False", span]]]]
    )
    print("controls", *controls, flush=True)
    require(controls == ["match", "goal"])
    inputs = batches()
    root = WORK / ("batch-replay-" + engine)
    root.mkdir(mode=0o700, exist_ok=True)
    private(root)
    anchors = Counter()
    extra = Counter()
    keys = []
    reuse = 0
    for req in inputs:
        check()
        if time.monotonic() >= deadline:
            break
        k = digest([engine, req])
        cursor = root / k
        if cursor.exists():
            h = private(cursor).read_text()
            require(re.fullmatch("[0-9a-f]{64}", h))
            rec = json.loads(private(root / h).read_bytes())
            require(digest(rec) == h and rec["input"] == k)
            reuse += 1
        else:
            rec = dict(input=k, results=invoke(cmd, req))
            check()
            h = digest(rec)
            immutable(root / h, s.encode(rec))
            immutable(cursor, h.encode())
        vals = rec["results"]
        require(
            len(vals) == len(req[1][1])
            and set(vals) <= single.RESULTS | {"process_hold", "timeout"}
        )
        anchors[vals[-1]] += 1
        extra.update(vals[:-1])
        keys.append(h)
        print("complete", len(keys), flush=True)
    check()
    return dict(
        engine=engine,
        implementation=s.f.sha(Path(__file__)),
        lean=s.f.sha(source),
        parent=REFERENCE,
        commitment=digest(keys),
        anchors=anchors,
        additional=extra,
        reused=reuse,
        controls=controls,
        scheduled=16,
        completed=len(keys),
        finished=len(keys) == 16,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = OUT / ("batch_replay" + label + ".json")
    require(not dest.exists())
    with reserve("pc_batchreplay", 190, 2):
        check(190)
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
