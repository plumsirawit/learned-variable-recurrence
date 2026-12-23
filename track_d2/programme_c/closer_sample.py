"""Replay the predetermined 50 standalone simple closures. No substitutions."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import gzip, json, re, sys, tarfile, time
from pathlib import Path
from . import direct_replay as replay, span_census as s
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

FRAME = "b4a71f089d790003bfe413072a70b98295e0f63614a658254b665303b3342562"
DRIVER = "def7f9c790b32e8536dfab0f2e7c28e79c428c05c38e03e02a32adba4d44ae52"
HOLD = re.compile(
    r"(?m)^\s*(?:#eval|#run|run_cmd|run_elab|unsafe\b|initialize\b|builtin_initialize\b)|\b(?:run_tac|evalTactic|IO\.Process)\b"
)


def requests():
    path = REPORTS / "programme_c/sequence_spans1.json"
    require(s.f.sha(path) == FRAME)
    frame = json.loads(path.read_bytes())
    require(frame["finished"] and frame["grants"] == 0 and not frame["uses"])
    sample = json.loads(
        private(WORK / ("sequences-" + frame["engine"]) / "selection").read_bytes()
    )
    require(digest(sample) == frame["selection"] and len(sample["closer"]) == 50)
    data, sums = s.d.archive()
    hashes = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    tree = {}
    for path, (oid, blob, _) in s.d.inventory().items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        tree[blob, hashes[member]] = path, oid, member
    require(len(tree) == 8743)
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for rank, blob, trace, i in sample["closer"]:
            check()
            require(rank == digest(["pc-strata-v1", "closer", blob, trace, i]))
            path, oid, member = tree[blob, trace]
            z = tar.extractfile(member).read()
            require(sha256(z).hexdigest() == trace)
            doc = json.loads(gzip.decompress(z))
            require(doc["file"] == path and not doc["errors"])
            raw = s.f.git(s.f.SOURCE, "cat-file", "blob", oid)
            require(sha256(raw).hexdigest() == blob)
            row = doc["tactics"][i]
            lo = replay.offsets(raw, [row])[0]
            hi = lo + len(row["tactic"].encode())
            require(
                raw[lo:hi] == row["tactic"].encode()
                and s.f.clean(row["tactic"]) == row["tactic"]
            )
            yield rank, (raw[:hi].decode() + "\n", path, row["goals"], lo, hi)


def run():
    end = time.monotonic() + 325
    s.room(4 << 20)
    require(
        s.f.sha(Path(replay.__file__)) == DRIVER and s.f.sha(replay.LEAN) == replay.PIN
    )
    cmd = s.a.command()
    cmd[cmd.index(str(s.a.SOURCE))] = str(replay.LEAN)
    cmd[cmd.index("--cpu=400")] = "--cpu=18"
    engine = digest(
        [FRAME, DRIVER, replay.PIN, s.f.sha(Path(__file__)), s.f.sha(s.a.LEAN), cmd]
    )
    folder = WORK / ("closers-" + engine)
    folder.mkdir(mode=0o700, exist_ok=True)
    private(folder)
    counts = Counter()
    keys = []
    modules = set()
    cached = 0
    for rank, req in requests():
        if time.monotonic() >= end:
            break
        modules.add(req[1])
        k = digest([engine, rank, req])
        cursor = folder / k
        if cursor.exists():
            h = private(cursor).read_text()
            require(re.fullmatch("[0-9a-f]{64}", h))
            rec = json.loads(private(folder / h).read_bytes())
            require(digest(rec) == h and rec["input"] == k)
            cached += 1
        else:
            result = (
                "directive_hold" if HOLD.search(req[0]) else replay.invoke(cmd, *req)
            )
            check()
            rec = dict(input=k, result=result)
            h = digest(rec)
            immutable(folder / h, s.encode(rec))
            immutable(cursor, h.encode())
        require(
            rec["result"]
            in replay.RESULTS | {"process_hold", "timeout", "directive_hold"}
        )
        counts[rec["result"]] += 1
        keys.append(h)
        print("verified", len(keys), flush=True)
        require(counts["process_hold"] < 3)
    check()
    return dict(
        engine=engine,
        implementation=s.f.sha(Path(__file__)),
        parent=FRAME,
        commitment=digest(keys),
        counts=counts,
        modules=len(modules),
        cached=cached,
        scheduled=50,
        complete=len(keys),
        finished=len(keys) == 50,
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("closer_sample" + label + ".json")
    require(not dest.exists())
    with reserve("pc_closersample", 375, 2):
        check(375)
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
