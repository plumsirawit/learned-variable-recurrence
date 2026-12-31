"""Measure proof dependencies under both profiles. No retrieval authority or model features."""

from collections import Counter, defaultdict
import json
from pathlib import Path
from . import import_pairs
from .corpus import sha
from .night import active, OUT
from .policy_v4 import reviewed, SOURCES
from .release import stamp
from .release_audit import write
from .typed_census import read_receipt


def imports(profile, typed, targets):
    worker = import_pairs
    label = "import_" + profile
    link, rec, rows = read_receipt(
        label,
        "pairs.jsonl",
        dict(
            profile=profile,
            typed=typed,
            code=sha(Path(worker.__file__)),
            probe=worker.BUILD,
            lean_source=worker.SRC,
            release_approved=False,
        ),
    )
    if (
        len(rows) != 2677
        or stamp([r["module"] for r in rows]) != rec["order"]
        or rec["approved"] != sha(OUT / label / "approved.txt")
    ):
        raise ValueError("binding")
    found = set()
    errors = set()
    uncertain = set()
    for r in rows:
        if r["status"] not in {"empty", "ok"}:
            errors.add(r["module"])
        for u, v, k in r["pairs"]:
            if u == v or u not in targets or v not in targets or k not in {"signature", "theorem"}:
                raise ValueError("missing parent")
            found.add((u, v))
            if r.get("mismatches"):
                uncertain.add(u)
    if len(found) != sum(rec["kinds"].values()) or len({u for u, v in found}) != rec["parents"]:
        raise ValueError("coverage")
    return found, uncertain, dict(
        receipt=link,
        kinds=rec["kinds"],
        parents=rec["parents"],
        mismatches=rec["mismatches"],
        failed_modules=len(errors),
    )


def classify(local, imported, parents):
    grouped = defaultdict(set)
    stats = Counter()
    for k, pairs in [("local", local), ("imported", imported)]:
        for u, v in pairs:
            if u not in parents or v not in parents:
                continue
            if (parents[u]["path"] == parents[v]["path"]) != (k == "local"):
                raise ValueError("ownership")
            if u == v or v in grouped[u]:
                raise ValueError("pair")
            grouped[u].add(v)
            stats[k] += 1
            stats[parents[u]["role"] + "_uses_" + parents[v]["role"]] += 1
    return dict(
        edges=stats,
        parents=len(grouped),
        distinct_premises=len(set().union(*grouped.values())),
        same_role=sum(
            any(parents[u]["role"] == parents[v]["role"] for v in vs) for u, vs in grouped.items()
        ),
        by_role=Counter(parents[u]["role"] for u in grouped),
    )


def run():
    active()
    graph = reviewed(SOURCES, "supervision")
    key = graph["direct"]
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    typed, targets = import_pairs.confirmed()
    a, bad_a, first = imports("main", typed, targets)
    b, bad_b, second = imports("path", typed, targets)
    root = OUT / "typed_a"
    if sha(root / "pairs.json") != json.loads((root / "receipt.json").read_bytes())["edges"]:
        raise ValueError("local graph")
    local = {(u, v) for u, vs in json.loads((root / "pairs.json").read_bytes()).items() for v in vs}
    common = a & b
    changed = {u for u, v in a ^ b}
    held = changed | bad_a | bad_b
    stable = {(u, v) for u, v in common if u not in held}
    result = dict(
        typed=typed,
        default=first,
        project=second,
        source=key,
        local=len(local),
        only_default=len(a - b),
        only_project=len(b - a),
        different_parents=len(changed),
        affected_import_parents=len(held),
        common=len(common),
        stable_imported=len(stable),
        v4=classify(local, stable, parents),
        code=sha(Path(__file__)),
        uses=[],
        retrieval=False,
    )
    print(json.dumps(result, indent=2))
    write(OUT / "link_report.json", result)


if __name__ == "__main__":
    run()
