"""Compare per-action and per-parent verifier observations, including failed attempts."""

from collections import Counter
import json
from pathlib import Path

from . import boundary, cached
from .corpus import sha
from .night import active, OUT
from .release import stamp
from .release_audit import write


def cost(labels):
    wall = cpu = 0
    for label in labels:
        raw = (OUT / (label + ".time")).read_text()
        if "Exit status: 0" not in raw:
            raise ValueError("process")
        u, s, t = [
            line.split()[-1]
            for line in raw.splitlines()
            if "User time" in line or "System time" in line or "wall clock" in line
        ]
        cpu += float(u) + float(s)
        wall += sum(60**i * float(x) for i, x in enumerate(t.split(":")[::-1]))
    return dict(wall_seconds=round(wall, 2), cpu_seconds=round(cpu, 2))


def main():
    active()
    link, items, chains, order = boundary.population()
    p = boundary.spec(link)
    cold = {}
    pins = {}
    for name, sub in [("bound_pilot", order[:64]), ("bound_rest", order[64:])]:
        pins[name], rows = boundary.verify(name, p, sub)
        for r in rows:
            cold[(r["parent"], r["index"])] = r
    parents = sorted({u for u, _ in order}, key=lambda u: stamp(["cached", u]))
    results = Counter()
    pairs = Counter()
    complete = events = 0
    for name, sub in [("cache_pilot", parents[:32]), ("cache_rest", parents[32:])]:
        root = OUT / name
        pin = dict(
            boundary=stamp(p),
            tests=5,
            code=sha(Path(cached.__file__)),
            lean_source=cached.SRC,
            probe=cached.BUILD,
            uses=[],
            release_approved=False,
            order=stamp(sub),
            requested=len(sub),
            rows=sha(root / "rows.jsonl"),
        )
        pins[name] = sha(root / "receipt.json")
        with (root / "rows.jsonl").open() as f:
            rows = list(map(json.loads, f))
        counts = Counter(r["status"] for r in rows)
        if [r["parent"] for r in rows] != sub or json.loads(
            (root / "receipt.json").read_bytes()
        ) != dict(pin, counts=counts):
            raise ValueError("cache receipt")
        results.update(counts)
        for r in rows:
            u = r["parent"]
            n = r["requested"]
            if n != items[u][3] or len(r["events"]) > n:
                raise ValueError("count")
            ok = r["status"] == "matched"
            all_match = True
            for i, step in enumerate(chains[u]["steps"]):
                row = cold.pop((u, i))
                actual = r["events"][i] if i < len(r["events"]) else None
                expected = [row["prefix"], len(step["incoming"]), row["expected"]]
                all_match &= actual == expected
                same = (
                    row["status"] == "matched"
                    and ok
                    and actual == [row["prefix"], row["goals"], row["observed"]]
                )
                pairs["both_matched" if same else row["status"] + "/" + r["status"]] += 1
            if r["status"] in {"matched", "different"} and all_match != ok:
                raise ValueError("observation")
            if ok:
                complete += 1
                events += n
    if cold or sum(pairs.values()) != 5293 or sum(results.values()) != 1665:
        raise ValueError("coverage")
    report = dict(
        code=sha(Path(__file__)),
        pins=pins,
        counts=results,
        actions=pairs,
        matched_parents=complete,
        matched_events=events,
        chain=link,
        uses=[],
        release_approved=False,
        cold=cost(["bound_pilot", "bound_rest"]),
        cached=cost(["cache_pilot", "cache_rest"]),
    )
    write(OUT / "cached_summary.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
