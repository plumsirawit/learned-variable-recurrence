"""Fixed ordinary Mathlib prefix replay under isolation. Aggregate diagnostics only."""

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

from . import span_census as s
from .direct_actions import offsets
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

PILOT = "d3bb029de849e06e93eeb995d1066ff110d74a5131702c2f5b11d9fc95477fdd"
LEAN = Path(__file__).with_name("DirectReplay.lean")
PIN = "b57553ab6623b9711ad1a280d7fafb071e855434904872fa920bf40207ca389e"
RESULTS = set(
    "prefix_error missing ambiguous goal unsupported parse error open incomplete mismatch different match".split()
)


def invoke(cmd, src, path, goals, lo, hi):
    check(20)
    try:
        p = sp.run(
            cmd,
            input=s.encode([src, [path, [goals, [lo, hi]]]]) + b"\n",
            capture_output=True,
            timeout=18,
        )
    except sp.TimeoutExpired:
        return "timeout"
    if (
        p.returncode
        or p.stderr
        or p.stdout not in {k.encode() + b"\n" for k in RESULTS}
    ):
        return "process_hold"
    return p.stdout.decode().strip()


def requests():
    sel = REPORTS / "programme_c/direct_actions1.json"
    require(s.f.sha(sel) == PILOT)
    parent = json.loads(sel.read_bytes())
    key = parent["commitment"]
    ids = json.loads(private(WORK / ("direct-" + key)).read_bytes())
    require(digest(ids) == key and len(ids) == 16 and not parent["uses"])
    tree = {
        digest(["direct-module-v1", p]): (p, oid, h)
        for p, (oid, h, _) in s.d.inventory().items()
    }
    data, sums = s.d.archive()
    hashes = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for path_key, blob, trace, i in ids:
            check()
            path, oid, h = tree[path_key]
            member = "traces/" + path.replace("/", "__") + ".json.gz"
            require(blob == h and hashes[member] == trace)
            packed = tar.extractfile(member).read()
            require(sha256(packed).hexdigest() == trace)
            doc = json.loads(gzip.decompress(packed))
            require(not doc["errors"] and doc["file"] == path)
            raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
            require(sha256(raw).hexdigest() == blob)
            row = doc["tactics"][i]
            lo = offsets(raw, [row])[0]
            tactic = row["tactic"].encode()
            hi = lo + len(tactic)
            require(raw[lo:hi] == tactic and s.f.clean(row["tactic"]) == row["tactic"])
            yield raw[:hi].decode() + "\n", path, row["goals"], lo, hi


def run():
    deadline = time.monotonic() + 145
    s.room(8 << 20)
    require(s.f.sha(LEAN) == PIN)
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(LEAN)
    cmd[cmd.index("--cpu=400")] = "--cpu=18"
    demo = "example : True := by exact True.intro\n"
    lo = demo.index("exact")
    hi = len(demo) - 1
    controls = [
        invoke(cmd, demo, "Sample.lean", g, lo, hi) for g in ("⊢ True", "⊢ False")
    ]
    print("controls", *controls, flush=True)
    require(controls == ["match", "goal"])
    engine = digest([PILOT, PIN, s.f.sha(Path(__file__)), s.f.sha(s.a.LEAN), cmd])
    root = WORK / ("direct-replay-" + engine)
    root.mkdir(mode=0o700, exist_ok=True)
    private(root)
    counts = Counter()
    keys = []
    for req in requests():
        if time.monotonic() >= deadline:
            break
        k = digest([engine, req])
        cursor = root / k
        if cursor.exists():
            h = private(cursor).read_text()
            require(re.fullmatch("[0-9a-f]{64}", h))
            rec = json.loads(private(root / h).read_bytes())
            require(digest(rec) == h and rec["input"] == k)
        else:
            if re.search(
                r"(?m)^\s*(?:#eval|#run|run_cmd|run_elab|unsafe\b|initialize\b|builtin_initialize\b)|\b(?:run_tac|evalTactic|IO\.Process)\b",
                req[0],
            ):
                outcome = "directive_hold"
            else:
                outcome = invoke(cmd, *req)
            check()
            rec = dict(input=k, result=outcome)
            h = digest(rec)
            immutable(root / h, s.encode(rec))
            immutable(cursor, h.encode())
        require(
            rec["result"] in RESULTS | {"process_hold", "timeout", "directive_hold"}
        )
        keys.append(h)
        counts[rec["result"]] += 1
        print("complete", len(keys), flush=True)
    check()
    return dict(
        engine=engine,
        implementation=s.f.sha(Path(__file__)),
        lean=PIN,
        parent=PILOT,
        commitment=digest(keys),
        counts=counts,
        scheduled=16,
        completed=len(keys),
        finished=len(keys) == 16,
        controls=controls,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("direct_replay" + label + ".json")
    require(not dest.exists())
    with reserve("pc_directreplay", 185, 2):
        check(185)
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
