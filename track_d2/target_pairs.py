"""Cold structural comparison of flagged display controls and deterministic sentinels."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

from .cohort3 import binding, documents
from .corpus import sha
from .frontier import digest
from .night import OUT, active
from .release import stamp
from .release_audit import write
from .replay import prefix
from .targets import inspect, BUILD


def structural(item):
    lines, row = item
    pair = []
    for new in [False, True]:
        text, name = prefix(lines, row, new=new, preserve=True)
        src = text.removesuffix("\n#print axioms " + name + "\n")
        if text == src:
            raise ValueError("frame")
        request = {len(src.encode()): dict(name=name, id=row["id"])}
        status, found = inspect(src + "\n", request)
        pair.append(dict(source=digest(src + "\n"), status=status, found=found))
        if status != "ok" or len(found) != 1:
            status = ("fresh_" if new else "original_") + (
                status if status != "ok" else "unverified"
            )
            break
    else:
        a, b = [x["found"][0] for x in pair]
        status = "pass"
        if a["target"] != b["target"]:
            status = "type_changed"
        elif a["axioms"] != b["axioms"]:
            status = "axioms_changed"
    return dict(parent=row["id"], checks=pair, outcome=status)


def reviewed_checks(group):
    # Join by exact approved parent, never trust log order to assign a split.
    folders = {
        "extra": [("extra3.json", "extra3.jsonl")],
        "initial": [
            ("pilot3/receipt.json", "pilot3/rows.jsonl"),
            ("cold1/receipt.json", "cold1/rows.jsonl"),
        ],
    }
    items = {}
    hashes = []
    for spec, rows in folders[group]:
        rec = json.loads((OUT / spec).read_bytes())
        path = OUT / rows
        if sha(path) != rec["rows"] or rec["checker"] != sha(
            Path(__file__).with_name("prefix_audit.py")
        ):
            raise ValueError("prefix audit drift")
        hashes.append(rec["rows"])
        keys = []
        with path.open() as f:
            for line in f:
                data = json.loads(line)
                uid = data["parent"]
                if uid in items:
                    raise ValueError("duplicate")
                items[uid] = data
                keys.append(uid)
        if stamp(keys) != rec["order"]:
            raise ValueError("order drift")
    if len(items) != {"extra": 657, "initial": 14791}[group]:
        raise ValueError("wrong population")
    return items, hashes


def main(group):
    active()
    rows, hashes = reviewed_checks(group)
    jobs = {}
    for _, text, rs in documents({"sft"}, group == "extra"):
        lines = text.splitlines(True)
        for r in rs:
            uid = r["id"]
            if uid in rows:
                for i, check in enumerate(rows[uid]["checks"]):
                    src, name = prefix(lines, r, new=bool(i), preserve=True)
                    if digest(src + "#check " + name + "\n") != check["source"]:
                        raise ValueError("prefix mismatch")
                jobs[uid] = (lines, r)
    if jobs.keys() != rows.keys():
        raise ValueError("scope mismatch")
    sample = sorted(u for u, r in rows.items() if r["outcome"] == "pass")[:32]
    ids = sample + sorted(u for u, r in rows.items() if r["outcome"] != "pass")
    if len(ids) > 512:
        raise ValueError("investigate the preceding stage")
    dest = OUT / ("paired_" + group)
    dest.mkdir(mode=0o700)
    path = dest / "rows.jsonl"
    counts = Counter()
    with ThreadPoolExecutor(5) as pool, path.open("x") as out:
        for record in pool.map(structural, [jobs[u] for u in ids]):
            print(json.dumps(record), file=out, flush=True)
            previous = rows[record["parent"]]["outcome"]
            counts[previous + "_to_" + record["outcome"]] += 1
            if previous == "pass" and record["outcome"] != "pass":
                raise ValueError("sentinel failed")
    result = dict(
        **binding(),
        prefix_logs=hashes,
        cohort=group,
        controls=len(sample),
        cases=len(ids),
        checks=counts,
        probe=BUILD,
        rows=sha(path),
        code=sha(Path(__file__)),
        uses=[]
    )
    write(dest / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
