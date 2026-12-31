"""Isolate the single additional mismatch without revealing input data."""

from pathlib import Path
import json
import re
import sys

from . import batch_replay as b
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

PIN = "cca836464b280dfbd81704960f102f0adfbf533c4acaa973f0ca8154e14caa33"


def run():
    check(85)
    ref = b.read(b.OUT / "batch_replay1.json", PIN)
    require(b.s.f.sha(Path(b.__file__)) == ref["implementation"])
    root = private(WORK / ("batch-replay-" + ref["engine"]))
    keys = []
    cases = []
    for req in b.batches():
        k = digest([ref["engine"], req])
        h = private(root / k).read_text()
        require(re.fullmatch("[0-9a-f]{64}", h))
        rec = json.loads(private(root / h).read_bytes())
        require(digest(rec) == h and rec["input"] == k)
        keys.append(h)
        src, (path, queries) = req
        for (goal, (lo, hi)), status in zip(queries, rec["results"], strict=True):
            if status == "mismatch":
                cases.append((src, path, goal, lo, hi))
    require(digest(keys) == ref["commitment"] and len(cases) == 1)
    [(src, path, goal, lo, hi)] = cases
    short = src.encode()[:hi].decode() + "\n"
    require(len(short) < len(src) and b.s.f.sha(b.single.LEAN) == b.single.PIN)
    cmd = b.s.a.command()
    cmd[cmd.index("--cpu=400")] = "--cpu=18"
    j = cmd.index(str(b.s.a.SOURCE))
    cmd[j] = str(b.single.LEAN)
    solo = [b.single.invoke(cmd, text, path, goal, lo, hi) for text in (src, short)]
    check()
    return dict(
        parent=PIN,
        implementation=b.s.f.sha(Path(__file__)),
        same_prefix=solo[0],
        own_prefix=solo[1],
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("batch_difference" + label + ".json")
    require(not dest.exists())
    with reserve("pc_batchdifference", 85, 2):
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
