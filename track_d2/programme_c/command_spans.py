"""Account for the residual actions without trusting file-wide parsing or granting a role."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import subprocess as sp
import sys
import tarfile
import time

from .span_census import (
    digest,
    encode,
    WORK,
    check,
    room,
    REPORTS,
    immutable,
    private,
    require,
    reserve,
)
from . import action_spans as a, trace_delivery as d, full_tree as f

PRIOR = "37d34d88fe213c1a2f2b066742e77b7eafe5d8eccd211531b9fd039b3526cdc2"


def controls(proc):
    text = "theorem α : True := by trivial\ndef k : Nat := by exact 1\n"
    raw = text.encode()
    one, two = raw.index(b"trivial"), raw.index(b"exact")
    errors, _, hits, cmds = a.ask(
        proc,
        text,
        [(one, "trivial"), (two, "exact 1"), (two, "exact 2")],
        commands=True,
    )
    require(not errors and set(hits) == {0, 1} and [c[2] for c in cmds] == [1, 2])
    require(hits[1][0][0] == len(raw) - 1)


def diagnose(proc, text, old, queries, indices, groups, counts):
    raw = text.encode()
    prior = {row[0]: row for row in old}
    require(len(prior) == len(old))
    left = []
    ordinals = []
    for i, q, g in zip(indices, queries, groups, strict=True):
        if i in prior:
            _, category, off, end, lo, hi, _, exact = prior.pop(i)
            require(category == g and lo <= off == q[0] < end <= hi <= len(raw))
            require((raw[off:end] == q[1].encode()) == exact)
            if g == "preliminary":
                counts["prior_full" if exact else "prior_mismatch"] += 1
        elif g == "preliminary":
            left.append(q)
            ordinals.append(i)
    require(not prior)
    if not left:
        return []
    errors, parsed, hits, commands = a.ask(proc, text, left, commands=True)
    classes = ["diagnostic", "theorem", "declaration", "other"]
    exacts = []
    for i, (off, tactic) in enumerate(left):
        if i not in parsed:
            counts["unparsed_label"] += 1
            continue
        container = [(lo, hi, kind) for lo, hi, kind in commands if lo <= off < hi]
        if len(container) != 1:
            counts["no_unique_parent"] += 1
            continue
        lo, hi, kind = container[0]
        name = classes[kind]
        if len(hits[i]) != 1:
            counts[name + "_unmatched"] += 1
            continue
        end, x, y = hits[i][0]
        require((lo, hi) == (x, y) and kind in (2, 3))
        if raw[off:end] != tactic.encode():
            counts[name + "_mismatch"] += 1
            continue
        counts[name + "_full"] += 1
        exacts.append([ordinals[i], off, end, lo, hi, kind, errors])
    return exacts


def run():
    stop = time.monotonic() + 330
    room(128 << 20)
    pilot = REPORTS / "programme_c/span_census1.json"
    require(f.sha(pilot) == PRIOR)
    receipt = json.loads(pilot.read_bytes())
    prior = private(WORK / ("span-index-" + receipt["engine"]))
    tree = d.inventory()
    paths = sorted(tree, key=lambda p: sha256(("pc-span-v1/" + p).encode()).digest())
    source = [private(prior / str(j)).read_text() for j in range(0, len(paths), 128)]
    require(digest(source) == receipt["commitment"])
    engine = digest(
        [
            PRIOR,
            a.PIN,
            f.sha(Path(a.__file__)),
            f.sha(Path(__file__)),
            f.sha(Path(f.__file__)),
        ]
    )
    root = WORK / ("command-index-" + engine)
    root.mkdir(mode=0o700, exist_ok=True)
    private(root)
    total = Counter()
    done = 0
    chunks = []
    data, _ = d.archive()
    with sp.Popen(
        a.command() + ["allCommands"], stdin=sp.PIPE, stdout=sp.PIPE
    ) as proc, tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        try:
            controls(proc)
            for index, h in enumerate(source):
                check()
                if time.monotonic() >= stop:
                    break
                start = index * 128
                marker = root / str(start)
                if marker.exists():
                    key = private(marker).read_text()
                    require(len(key) == 64 and set(key) <= set("0123456789abcdef"))
                    block = json.loads(private(root / key).read_bytes())
                    require(digest(block) == key)
                else:
                    old = json.loads(private(prior / h).read_bytes())
                    batch = paths[start : start + 128]
                    require(
                        digest(old) == h
                        and digest(batch) == old["paths"]
                        and old["begin"] == start
                    )
                    counts = Counter()
                    bindings = []
                    for path, (blob, trace, prior_hits) in zip(
                        batch, old["members"], strict=True
                    ):
                        check()
                        data = tar.extractfile(
                            "traces/" + path.replace("/", "__") + ".json.gz"
                        ).read()
                        require(
                            sha256(data).hexdigest() == trace and tree[path][1] == blob
                        )
                        doc = json.loads(gzip.decompress(data))
                        require(doc["file"] == path)
                        if doc["errors"]:
                            require(not prior_hits)
                            bindings.append([])
                            continue
                        raw = f.git(f.SOURCE, "cat-file", "blob", tree[path][0])
                        require(sha256(raw).hexdigest() == blob)
                        text = raw.decode()

                        def collect(q, i, g):
                            return diagnose(proc, text, prior_hits, q, i, g, counts)

                        bindings.append(a.audit(proc, doc, text, {}, collect=collect))
                    require(
                        sum(counts.values())
                        == old["counts"].get("preliminary", {}).get("rows", 0)
                    )
                    block = dict(
                        engine=engine,
                        parent=h,
                        counts=counts,
                        bindings=bindings,
                        uses=[],
                    )
                    key = digest(block)
                    immutable(root / key, encode(block))
                    immutable(marker, key.encode())
                require(
                    block["engine"] == engine
                    and block["parent"] == h
                    and not block["uses"]
                )
                total.update(block["counts"])
                chunks.append(key)
                done += len(block["bindings"])
                print("verified", done, flush=True)
        finally:
            proc.stdin.close()
        require(proc.wait() == 0)
    check()
    if done == len(paths):
        require(
            sum(total.values()) == 410484
            and total["prior_full"] == 262948
            and total["prior_mismatch"] == 252
        )
    return dict(
        engine=engine,
        parent=PRIOR,
        commitment=digest(chunks),
        counts=total,
        complete=done,
        finished=done == len(paths),
        grants=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = REPORTS / "programme_c" / ("command_spans" + label + ".json")
    require(not target.exists())
    with reserve("pc_commandspans", 400, 2):
        check(400)
        immutable(target, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
