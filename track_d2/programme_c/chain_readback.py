"""Rebuild every request and verify the ordered nonfinal sample commitment."""

from pathlib import Path
from collections import Counter
import json, re, sys
from . import chain_sample as chain, span_census as s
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

PIN = "9dda55fd4678e945b5f35b94b96fc7f9824deaa25b5c436cef8e79d7591a642c"
OUT = REPORTS / "programme_c"


def run():
    check(60)
    path = OUT / "chain_sample1.json"
    require(s.f.sha(path) == PIN)
    doc = json.loads(path.read_bytes())
    require(
        doc["finished"]
        and not doc["uses"]
        and doc["grants"] == 0
        and doc["parent"] == chain.c.FRAME
    )
    require(
        doc["implementation"] == s.f.sha(Path(chain.__file__))
        and s.f.sha(chain.SOURCE) == doc["lean"]
    )
    folder = private(WORK / ("chains-" + doc["engine"]))
    counts = Counter()
    steps = Counter()
    keys = []
    seen = set()
    modules = set()
    for rank, req in chain.requests():
        k = digest([doc["engine"], req])
        h = private(folder / k).read_text()
        require(re.fullmatch("[0-9a-f]{64}", h))
        row = json.loads(private(folder / h).read_bytes())
        require(
            digest(row) == h and row["input"] == k and row["result"] in chain.OUTCOMES
        )
        keys.append([rank, h])
        counts[row["result"]] += 1
        if k not in seen:
            steps[row["result"]] += len(req[1][1])
        seen.add(k)
        modules.add(req[1][0])
    require(
        digest(keys) == doc["commitment"]
        and counts == doc["counts"]
        and len(keys) == doc["complete"] == 50
    )
    require(len(modules) == doc["modules"] and len(seen) == doc["blocks"])
    require(
        sum(steps.values()) == doc["block_steps"]
        and steps["match"] == doc["matched_steps"]
    )
    check()
    return dict(
        parent=PIN,
        implementation=s.f.sha(Path(__file__)),
        draws=counts,
        unique_block_steps=steps,
        grants=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    dest = OUT / ("chain_readback" + label + ".json")
    require(not dest.exists())
    with reserve("pc_chainreadback", 60, 2):
        immutable(dest, (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode())
