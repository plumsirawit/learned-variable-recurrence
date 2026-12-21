"""Check the kernel target on every fresh-name cold prefix in the v3 SFT side."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from .cohort3 import documents, binding
from .corpus import sha
from .frontier import digest
from .night import OUT, active
from .qualified import inspect, BUILD, SRC
from .release import stamp
from .release_audit import write
from .replay import prefix


def check(item):
    lines, row = item
    text, name = prefix(lines, row, new=True, preserve=True)
    source = text.removesuffix("\n#print axioms " + name + "\n")
    if source == text:
        raise ValueError("unexpected frame")
    result, found = inspect(source + "\n", {len(source.encode()): dict(id=row["id"], name=name)})
    return dict(
        parent=row["id"],
        source=digest(source + "\n"),
        status=result if result != "ok" or found else "missing",
        found=found,
    )


def main(label, workers):
    active()
    if label not in {"fresh_pilot", "fresh_all"} or not 1 <= workers <= 14:
        raise ValueError("bounds")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    rows = {}
    for _, raw, rs in documents({"sft"}):
        lines = raw.splitlines(True)
        for r in rs:
            rows[r["id"]] = lines, r
    ids = sorted(rows, key=lambda uid: stamp(["fresh", uid]))
    if len(ids) != 15448:
        raise ValueError("identities")
    code = sha(Path(__file__))
    engine = sha(Path(__file__).with_name("qualified.py"))
    if label == "fresh_pilot":
        ids = ids[:32]
    else:
        pilot = json.loads((OUT / "fresh_pilot/receipt.json").read_bytes())
        if pilot["code"] != code or pilot["engine"] != engine or pilot["results"] != {"ok": 32}:
            raise ValueError("pilot")
        ids = ids[32:]
    pin = dict(
        **binding(),
        code=code,
        engine=engine,
        probe=BUILD,
        lean_source=SRC,
        order=stamp(ids),
        uses=[],
        release_approved=False
    )
    write(dest / "spec.json", pin)
    count = Counter()
    path = dest / "rows.jsonl"
    with ThreadPoolExecutor(workers) as pool, path.open("x") as out:
        for n, r in enumerate(pool.map(check, [rows[k] for k in ids]), 1):
            count[r["status"]] += 1
            print(json.dumps(r), file=out, flush=True)
            if n % 250 == 0:
                print(n, count, flush=True)
            if n >= 100 and n - count["ok"] > n * 0.05:
                raise ValueError("unexpected error rate")
    obj = dict(pin, results=count, requested=len(ids), rows=sha(path))
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
