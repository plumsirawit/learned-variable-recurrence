"""Reconcile independent target logs. Premise evidence is private and audit-only."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from . import qualified, targets, project_check
from .cohort3 import SOURCES, binding, documents
from .corpus import sha
from .night import OUT, active
from .release import stamp, HASH
from .release_audit import write
from .replay import ALLOWED


def read_receipt(folder, filename, pin):
    dest = OUT / folder
    receipt = dest / "receipt.json"
    obj = json.loads(receipt.read_bytes())
    path = dest / filename
    expected = dict(**binding(), **pin, rows=sha(path), uses=[])
    if any(obj[k] != v for k, v in expected.items()):
        raise ValueError("audit evidence drift")
    with path.open() as f:
        rows = list(map(json.loads, f))
    return sha(receipt), obj, rows


def identities():
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    ids = {}
    for j, raw, rows in documents({"dense", "sft"}):
        off = [0]
        for line in raw.splitlines(True):
            off.append(off[-1] + len(line.encode()))
        group = {}
        for r in rows:
            u = r["id"]
            info = parents[u]
            group[u] = dict(
                role=info["role"],
                module=info["path"].removesuffix(".lean").replace("/", "."),
                stop=off[r["line"] - 1] + len((r["head"] + r["body"]).encode()),
                name=r["name"],
            )
        if len(group) != len(rows) or j in ids:
            raise ValueError("collision")
        ids[j] = group
    if len(ids) != 2677:
        raise ValueError("scope")
    return ids


def read_pass(label, ids):
    worker = {"target_full": targets, "project_all": project_check}.get(label, qualified)
    pin = dict(
        code=sha(Path(worker.__file__)),
        probe=worker.BUILD,
        lean_source=worker.SRC,
        order=stamp(sorted(ids, key=stamp)),
        requested=47384,
        release_approved=False,
    )
    link, obj, rows = read_receipt(label, "audit.jsonl", pin)
    if [r["module"] for r in rows] != sorted(ids, key=stamp) or Counter(
        r["status"] for r in rows
    ) != obj["results"]:
        raise ValueError("module coverage")
    checked = {}
    for row in rows:
        group = ids[row["module"]]
        if row["requested"] != len(group) or (row["status"] != "ok" and row["found"]):
            raise ValueError("failure")
        for d in row["found"]:
            u = d["parent"]
            if (
                u in checked
                or group[u]["stop"] != d["stop"]
                or set(d["axioms"]) - ALLOWED
                or not HASH.fullmatch(d["target"])
                or not ("." + d["name"]).endswith("." + group[u]["name"])
            ):
                raise ValueError("binding")
            checked[u] = d
    if len(checked) != obj["checked"]:
        raise ValueError("count")
    return dict(receipt=link, modules=obj["results"], found=len(checked)), checked


def consensus(keys, baseline, first, second):
    ok = {}
    held = {}
    for u in keys:
        a, b = first.get(u), second.get(u)
        if not a or not b:
            held[u] = "unconfirmed" if a or b else "missing"
        elif a != b or baseline.get(u, a) != a:
            held[u] = "disagreement"
        else:
            ok[u] = a
    return ok, held


def links(info, ok):
    table = {(info[u]["module"], d["name"]): u for u, d in ok.items()}
    if len(table) != len(ok):
        raise ValueError("ambiguous owner")
    edges = defaultdict(list)
    counts = Counter()
    for u, d in ok.items():
        here = info[u]["module"]
        for name, owner in d["prior"]:
            v = table.get((here if owner is None else owner, name))
            if not v:
                counts["outside_confirmed_graph"] += 1
                continue
            if (
                u == v
                or v in edges[u]
                or (owner is None and ok[v]["stop"] >= d["stop"])
                or owner == here
            ):
                raise ValueError("premise identity or visibility")
            edges[u].append(v)
            counts["local" if owner is None else "imported"] += 1
            counts[info[u]["role"] + "_uses_" + info[v]["role"]] += 1
    return dict(edges), counts


def overview(info, ok):
    roles = {}
    groups = {}
    edges, stats = links(info, ok)
    for role in ("dense", "sft"):
        cohort = [u for u in info if info[u]["role"] == role]
        kept = [u for u in cohort if u in ok]
        groups[role] = Counter(ok[u]["target"] for u in kept)
        roles[role] = dict(
            total=len(cohort),
            confirmed=len(kept),
            types=len(groups[role]),
            repeated_type_groups=sum(x > 1 for x in groups[role].values()),
            with_reference=sum(bool(ok[u]["prior"]) for u in kept),
            with_pair=sum(u in edges for u in kept),
            with_same_role=sum(
                any(info[v]["role"] == role for v in edges.get(u, ())) for u in kept
            ),
        )
    cross = set(groups["dense"]) & set(groups["sft"])
    return (
        dict(
            roles=roles,
            distinct_types=len(set(groups["dense"]) | set(groups["sft"])),
            shared_types=len(cross),
            shared_parents={r: sum(g[t] for t in cross) for r, g in groups.items()},
            pairs=stats,
            distinct_premises=len({v for vs in edges.values() for v in vs}),
        ),
        edges,
    )


def run(label):
    active()
    if label not in ("typed_a", "typed_b"):
        raise ValueError("destination")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    ids = identities()
    passes = {}
    found = []
    for name in ("target_full", "scope_a", "scope_b"):
        pin, rows = read_pass(name, ids)
        passes[name] = pin
        found.append(rows)
    info = {u: d for group in ids.values() for u, d in group.items()}
    if len(info) != 47384:
        raise ValueError("coverage")
    ok, held = consensus(info, *found)
    passes["project_all"], reference = read_pass("project_all", ids)
    comparison = Counter()
    drift = Counter()
    for u in info:
        if u not in ok:
            comparison["reference_only" if u in reference else "neither"] += 1
        elif u not in reference:
            comparison["default_only"] += 1
            held[u] = "no_project"
            del ok[u]
        elif reference[u] != ok[u]:
            comparison["changed"] += 1
            drift.update(k for k, v in ok[u].items() if reference[u][k] != v)
            held[u] = "project_changed"
            del ok[u]
        else:
            comparison["same"] += 1
    stats, edges = overview(info, ok)
    obj = dict(
        **binding(),
        **stats,
        passes=passes,
        comparison=comparison,
        differing_fields=drift,
        code=sha(Path(__file__)),
        recovered=len(ok.keys() - found[0].keys()),
        held=Counter(held.values()),
        excluded=write(dest / "held.json", held),
        evidence=write(dest / "targets.json", ok),
        edges=write(dest / "pairs.json", edges),
        uses=[],
        release_approved=False
    )
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
