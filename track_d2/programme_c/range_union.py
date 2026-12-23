"""Deduplicate literal goal/tactic digests across completed diagnostic readbacks."""

from collections import Counter
import json
import re
import sys
from pathlib import Path
from . import module_readback as draw, range_readback as ext
from .module_range import WORK, check, digest, immutable, private, require, reserve, s

OUT = draw.m.b.OUT


def union(pins):
    require(pins and s.f.sha(OUT / "module_readback1.json") == ext.m.PRIOR)
    require(pins[0] == ext.m.PRIOR)
    pairs = set()
    counts = Counter()
    first = 0
    selectors = set()
    held = {}
    for entry in pins:
        check()
        # A partial draw is a gap in the population. Never count its prefix.
        if entry.startswith("hold-"):
            path = OUT / f"module_range{first}_1.json"
            require(first >= ext.m.FIRST and s.f.sha(path) == entry[5:])
            doc = json.loads(path.read_bytes())
            require(doc["lane"] == first and doc["implementation"] == ext.PIN)
            require(not doc["finished"] and 0 <= doc["complete"] < doc["scheduled"])
            require(not any(doc[k] for k in ("training", "release", "grants", "uses")))
            held[str(first)] = dict(
                complete=doc["complete"], scheduled=doc["scheduled"], sha256=entry[5:]
            )
            first += 1
            continue
        label, sep, pin = entry.rpartition("-")
        require(not sep or (first and re.fullmatch("[1-9][0-9]*", label)))
        label = label or "1"

        reader, mode = (ext, "range") if first else (draw, "draw")
        name = f"range_readback{first}_{label}" if first else "module_readback1"
        path = OUT / (name + ".json")
        require(s.f.sha(path) == pin)
        report = json.loads(path.read_bytes())
        require(report["implementation"] == s.f.sha(Path(reader.__file__)))
        require(s.f.sha(Path(reader.m.__file__)) == reader.PIN)
        require(not any(report[k] for k in ("training", "release", "grants", "uses")))
        receipts = report["receipts"]
        if not first:
            receipts = {str(i): h for i, h in enumerate(receipts)}
        require(
            receipts
            and set(map(int, receipts)) == set(range(first, first + len(receipts)))
        )
        chunk = set()
        steps, blocks, modules = Counter(), Counter(), Counter()
        for lane, h in receipts.items():
            check()
            file = OUT / f"module_{mode}{lane}_1.json"
            require(s.f.sha(file) == h)
            doc = json.loads(file.read_bytes())
            require(
                doc["lane"] == int(lane)
                and doc["finished"]
                and doc["implementation"] == reader.PIN
            )
            require(
                doc["engine"] == report["engine"] and doc["selected"] not in selectors
            )
            require(not any(doc[k] for k in ("training", "release", "grants", "uses")))
            selectors.add(doc["selected"])
            folder = private(WORK / f"module-{mode}-{doc['engine']}-{lane}")
            values = json.loads(
                private(folder / ("pairs-" + doc["commitment"])).read_bytes()
            )
            require(
                digest(values) == doc["pairs"]
                and len(values) == doc["unique"]
                and values == sorted(set(values))
            )
            require(all(re.fullmatch("[a-f0-9]{64}", x) for x in values))
            chunk.update(values)
            steps.update(doc["steps"])
            blocks.update(doc["counts"])
            modules.update(doc["modules"])
        require(
            steps == report["steps"]
            and blocks == report["blocks"]
            and modules == report["modules"]
        )
        require(
            len(chunk) == report["unique_pairs"]
            and sum(modules.values()) == report["complete"]
        )
        counts.update(
            modules=report["complete"],
            matched_steps=steps["match"],
            matched_blocks=blocks["match"],
            cross_group_repeats=len(pairs & chunk),
            within_group_repeats=steps["match"] - len(chunk),
        )
        pairs.update(chunk)
        first += len(receipts)
    require(
        len(pairs) + counts["cross_group_repeats"] + counts["within_group_repeats"]
        == counts["matched_steps"]
    )
    return dict(
        counts=counts,
        distinct_literal_pairs=len(pairs),
        parents=pins,
        excluded_ranges=held,
        implementation=s.f.sha(Path(__file__)),
        uses=[],
        training=False,
        release=False,
        grants=0,
    )


if __name__ == "__main__":
    label, *pins = sys.argv[1:]
    target = OUT / f"range_union{label}.json"
    require(label.isdigit() and not target.exists())
    with reserve("pc_rangeunion", 30, 1):
        check(30)
        result = union(pins)
        check()
        immutable(
            target, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        )
