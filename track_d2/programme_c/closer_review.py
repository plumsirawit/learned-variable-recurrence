"""Check the full selection commitment, then diagnose only the one held example."""

from collections import Counter
import json
from pathlib import Path
import re, sys
from . import closer_sample as c, difference_kind as diff
from .span_census import (
    WORK,
    REPORTS,
    check,
    require,
    private,
    digest,
    reserve,
    immutable,
)
from . import span_census as s

PIN = "d2bc8564f33fc339cd736452632260bc65ccba7c811cf4bed4b4a093decdcd10"


def run():
    check(50)
    ref = diff.b.read(diff.b.OUT / "closer_sample1.json", PIN)
    require(
        ref["finished"]
        and ref["parent"] == c.FRAME
        and ref["implementation"] == s.f.sha(Path(c.__file__))
    )
    folder = private(WORK / ("closers-" + ref["engine"]))
    keys = []
    failed = []
    counts = Counter()
    for rank, req in c.requests():
        k = digest([ref["engine"], rank, req])
        h = private(folder / k).read_text()
        require(re.fullmatch("[0-9a-f]{64}", h))
        row = json.loads(private(folder / h).read_bytes())
        require(digest(row) == h and row["input"] == k)
        keys.append(h)
        counts[row["result"]] += 1
        if row["result"] == "mismatch":
            failed.append(req)
    require(
        len(keys) == 50
        and digest(keys) == ref["commitment"]
        and counts == ref["counts"]
        and len(failed) == 1
    )
    lean = "a6e6970b6f274ae36098e594b023b7c55fddf827133d255da4752445c740ca3f"
    source = private(WORK / ("Difference-" + lean + ".lean"))
    require(s.f.sha(source) == lean and not c.HOLD.search(failed[0][0]))
    cmd = s.a.command()
    cmd[cmd.index("--cpu=400")] = "--cpu=18"
    cmd[cmd.index(str(s.a.SOURCE))] = str(source)
    result = diff.diagnose(cmd, *failed[0])
    check()
    return dict(
        parent=PIN,
        lean=lean,
        implementation=s.f.sha(Path(__file__)),
        checked=len(keys),
        held_diagnostic=result,
        grants=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = REPORTS / "programme_c" / ("closer_review" + label + ".json")
    require(not dest.exists())
    with reserve("pc_closerreview", 50, 2):
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
