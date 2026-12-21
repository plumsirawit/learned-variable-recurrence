"""Read-only work on the new direct v3 parent register. No legacy token data."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

from .corpus import sha
from .e_review import reviewed
from .f2_scan import F, REPORT, read
from .frontier import digest, inputs, MANIFEST
from .night import active, OUT
from .prefix_audit import check_row
from .release import stamp
from .release_audit import write
from .replay import runtime

SOURCES = OUT / "v3a"
PACK = OUT / "green3a"


def binding():
    return dict(
        lineage=sha(SOURCES / "lineage.json"),
        inputs=sha(SOURCES / "direct.jsonl"),
        implementation=sha(Path(__file__)),
        source=json.loads((SOURCES / "lineage.json").read_bytes())["direct"],
    )


def documents(roles, extra_only=False):
    active()
    runtime()
    expected = json.loads((REPORT.parent / "night/sources3.json").read_bytes())
    for role in roles:
        reviewed(SOURCES, {"dense": "pretraining", "sft": "supervision"}[role])
    if sha(SOURCES / "direct.jsonl") != expected["records"]:
        raise ValueError("input")
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    notices = json.loads((SOURCES / "direct-notices.json").read_bytes())
    allowed = {
        u: x + y
        for k, u, x, y in map(json.loads, (SOURCES / "direct.jsonl").read_text().splitlines())
        if k in ("whole", "source")
        and parents[u]["role"] in roles
        and (not extra_only or notices[parents[u]["path"]]["previous"] == "YELLOW")
    }
    if not extra_only and len(allowed) != sum({"dense": 31936, "sft": 15448}[r] for r in roles):
        raise ValueError("scope")
    paths = {parents[u]["path"] for u in allowed}
    pins = inputs(MANIFEST)
    for j, (p, oid, _) in enumerate(pins):
        if p not in paths:
            continue
        active()
        doc = read(F / "input" / f"{j:04}.json", pins)
        if (
            doc["group"] not in roles
            or notices[p]["oid"] != oid
            or notices[p]["source_sha256"] != digest(doc["raw"])
            or notices[p]["decision"] != "GREEN"
        ):
            raise ValueError("source")
        rows = []
        for r in doc["decls"]:
            u = r["id"]
            if u not in allowed:
                continue
            if (
                parents[u]["path"] != p
                or parents[u]["role"] != doc["group"]
                or allowed.pop(u) != r["head"] + r["body"]
            ):
                raise ValueError("row")
            rows.append({k: r[k] for k in ("line", "name", "id", "head", "body")})
        yield j, doc["raw"], rows
    if allowed:
        raise ValueError("unmatched")


def supplemental():
    active()
    jobs = []
    for _, raw, rows in documents({"sft"}, True):
        lines = raw.splitlines(True)
        jobs.extend((lines, row) for row in rows)
    if len(jobs) != 657:
        raise ValueError("scope")
    counts = Counter()
    path = OUT / "extra3.jsonl"
    with ThreadPoolExecutor(4) as pool, path.open("x") as f:
        for row in pool.map(check_row, jobs):
            print(json.dumps(row), file=f, flush=True)
            counts[row["outcome"]] += 1
            counts["calls"] += len(row["checks"])
    obj = dict(
        **binding(),
        checker=sha(Path(__file__).with_name("prefix_audit.py")),
        counts=counts,
        order=stamp([r["id"] for _, r in jobs]),
        rows=sha(path),
        uses=[],
    )
    write(OUT / "extra3.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] != ["extra"]:
        raise ValueError("task")
    supplemental()
