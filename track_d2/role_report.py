"""Count project-context evidence without creating a supervision pack or granting use."""

from collections import Counter
import json
from pathlib import Path

from . import project_role as role
from .amended import PAIRS, load, read_graph
from .corpus import sha
from .night import OUT, active
from .release import stamp
from .release_v4 import project
from .release_v5 import EXTRA as ADDITION
from .pack_extension5 import PROFILE
from .supply_joint import EXTRA


def main():
    active()
    pin, jobs = role.roster()
    folder = OUT / "role_a"
    rec = load(folder / "receipt.json")
    for label in ("role_a", "role_b"):
        root = OUT / label
        if (
            load(root / "receipt.json") != rec
            or sha(root / "rows.jsonl") != rec["rows"]
            or rec["controls"] != 7
            or any(rec[k] != v for k, v in pin.items())
        ):
            raise ValueError("replica")
    with (folder / "rows.jsonl").open() as f:
        rows = list(map(json.loads, f))
    ref = OUT / "project_all/audit.jsonl"
    with ref.open() as f:
        refs = {r["parent"]: r for d in map(json.loads, f) for r in d["found"]}
    good = set()
    for row, job in zip(rows, jobs, strict=True):
        path, lines, r, t, why = job
        u = r["id"]
        if row["parent"] != u or row["portable"] != why or refs[u] != t:
            raise ValueError("parent")
        for new, c in zip((False, True), row["checks"], strict=True):
            text, name = role.prefix(lines, r, new=new, preserve=True)
            raw = text.removesuffix("#print axioms " + name + "\n")
            suffix = name[len(r["name"]) :]
            expected = dict(t, name=t["name"] + suffix, stop=t["stop"] + len(suffix.encode()))
            del expected["parent"]
            if c["source"] != role.digest(raw) or (c["status"] == "ok") != (
                stamp(expected) == c["observed"]
            ):
                raise ValueError("evidence")
        if (row["status"] == "ok") != all(c["status"] == "ok" for c in row["checks"]):
            raise ValueError("checks")
        if row["status"] == "ok":
            good.add(u)
    if Counter(r["status"] for r in rows) != rec["counts"]:
        raise ValueError("status")
    _, m = read_graph(3)
    for label, receipt, field in [
        ("extra5a", ADDITION, "targets"),
        ("more5b", PROFILE, "project_targets"),
    ]:
        root = OUT / label
        if (
            sha(root / "receipt.json") != receipt
            or sha(root / "targets.json") != load(root / "receipt.json")[field]
        ):
            raise ValueError("extra targets")
    types = project()
    types.update(load(OUT / "extra5a/targets.json"))
    types.update({u: v["target"] for u, v in load(OUT / "more5b/targets.json").items()})
    previous = set()
    for name, h in [("v5b", role.BASE), ("extra_pack_a", EXTRA)]:
        root = OUT / name
        if (
            sha(root / "manifest.json") != h
            or sha(root / "direct.jsonl") != load(root / "manifest.json")["records"]
        ):
            raise ValueError("current")
        with (root / "direct.jsonl").open() as f:
            previous.update(
                types[u] for k, u, x, y in map(json.loads, f) if k in ("source", "whole")
            )
    if len(previous) != 47326:
        raise ValueError("types")
    added = set()
    for u in sorted(good):
        if types[u] not in previous:
            previous.add(types[u])
            added.add(u)
    totals = Counter()
    _, g, _ = PAIRS[3]
    index = g / "packed/sft.idx"
    if sha(index) != m["files"]["sft.idx"]:
        raise ValueError("labels")
    for line in index.read_text().splitlines():
        _, k, u, _, length, loss = line.split()
        if u in added:
            totals[k] += 1
            totals[k + "_answer"] += int(loss) - 1
            totals[k + "_fit2048"] += int(int(length) + 1 <= 2048)
            totals["labels"] += int(loss)
    if totals["whole"] != len(added):
        raise ValueError("length")
    seed = load(PAIRS[2][0] / "direct-parents.json")
    read_graph(2)
    report = dict(
        rec,
        receipt=sha(folder / "receipt.json"),
        audit=sha(Path(__file__)),
        historical_v2_scope=Counter(r["status"] for r in rows if r["parent"] in seed),
        additional_types=len(added),
        duplicates=len(good) - len(added),
        accounting=totals,
        projection=None,
        portable=False,
    )
    active()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
