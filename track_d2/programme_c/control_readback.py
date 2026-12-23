"""Validate both private control timelines without repeating proof execution."""

from collections import Counter
import json, re, sys
from pathlib import Path
from . import control_sample as pilot, span_census as s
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

PINS = {
    "container": "70cab7b902d2d015cfd9f49f8ec1dcd909752f6c541c748119aaf7fc39726577",
    "inner": "3018e699e442a6ca5cd7b7cf2629e54586b6552a668f5f7e9b54b8bcc4db7ae8",
}


def verify(kind):
    path = REPORTS / "programme_c" / (kind + "_sample1.json")
    require(s.f.sha(path) == PINS[kind])
    ref = json.loads(path.read_bytes())
    require(
        ref["implementation"] == s.f.sha(Path(pilot.__file__))
        and ref["parent"] == pilot.c.FRAME
    )
    require(
        ref["kind"] == kind
        and ref["finished"]
        and not ref["uses"]
        and not ref["grants"]
    )
    root = private(WORK / ("controls-" + ref["engine"]))
    keys = []
    counts = Counter()
    modules = set()
    for rank, path, hold, req in pilot.requests(kind):
        check()
        k = digest([ref["engine"], path, hold, req, rank if hold else None])
        h = private(root / k).read_text()
        require(re.fullmatch("[0-9a-f]{64}", h))
        row = json.loads(private(root / h).read_bytes())
        require(digest(row) == h and row["input"] == k)
        result = row["result"]
        require(not hold or hold == result)
        counts["local_" + result if kind == "inner" and not hold else result] += 1
        keys.append([rank, h])
        modules.add(path)
    require(len(keys) == ref["complete"] == 50 and ref["modules"] == len(modules))
    require(digest(keys) == ref["commitment"] and counts == ref["counts"])
    return counts


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("control_readback" + label + ".json")
    require(not dest.exists())
    with reserve("pc_controlreadback", 95, 2):
        check(95)
        results = {kind: verify(kind) for kind in PINS}
        check()
        data = dict(
            parents=PINS,
            implementation=s.f.sha(Path(__file__)),
            draws=results,
            inner_commitments_established=0,
            grants=0,
            training=False,
            release=False,
            uses=[],
        )
        immutable(dest, (json.dumps(data, sort_keys=True, indent=2) + "\n").encode())
