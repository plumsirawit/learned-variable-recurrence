"""Offline verification of expanded modules and paired proof replay. No admission."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import time
from . import extended_link as link, breadth_audit as audit, project_build as b
from . import extended_command as original, transport as t, released_replay as rr
from .digest_offer import check, pin, encode

from . import legacy_build as legacy

GROUPS = {legacy.COMB: [0], "DifferentialGeometry": [1]}
PAIRS = [
    "8c0e08c4c677d37e95e013e268254a762f93c0e1e9cc6e24a15ae7e43fb6fcd5",
    "a834ec91b8068d19d662947a492d9ea85514a96e1446a3cba6f922248273a460",
]
REGISTRY = "40dda1df9cb58d83a40e40392be2ef8e53bed1fd9642970457db89ad89842367"


def library(private, guard, project):
    if project == "DifferentialGeometry":
        root, built, report, origin = audit.library(private, guard)
        return (
            root,
            built,
            dict(
                matched_inventory=report["verified"],
                token=report["token"],
                registry=audit.RECEIPT,
            ),
            origin,
        )
    check(project == legacy.COMB)
    sources, expected, deps, token = legacy.plan(private, guard)
    root = t.private(private / ("legacy-" + token))
    raw = t.read(root, "progress-" + REGISTRY + ".json")
    check(pin(raw) == REGISTRY)
    report = json.loads(raw)
    check(report["finished"] and report["token"] == token and not report["pilot"])
    inventory = t.read(root, "inventory.json")
    check(pin(inventory) == report["verified"])
    built = json.loads(inventory)
    check(len(built) == 24 and built.keys() <= deps.keys())
    files = set()
    for path, doc in built.items():
        guard()
        check(set(deps[path]) <= built.keys() and doc["source"] == sources[path][1])
        check(
            t.read(root, pin(encode(path)) + ".json") == encode(doc)
            and doc["files"] == expected[path]
        )
        for name, h in doc["files"].items():
            rel = Path(path).parent / name
            files.add(rel)
            check(pin(t.read(root / "library" / rel.parent, name)) == h)
    lib = root / "library"
    check(
        files
        == {
            f.relative_to(lib)
            for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
    )
    (origin,) = {sources[path][0] for path in built}
    return (
        root,
        built,
        dict(matched_inventory=pin(inventory), token=token, registry=REGISTRY),
        origin,
    )


def run(private, guard, project, lane, seconds=375):
    check(lane in ("a", "b") and 0 < seconds <= 465)
    deadline = time.monotonic() + seconds
    root, built, inventory, origin = library(private, guard, project)
    breakdown = {}
    pairs = {}
    tasks = defaultdict(list)
    ids = set()
    for i in GROUPS[project]:
        spec = link.SCOPES[i]
        rows, pairs[spec[0]] = link.linked(private, guard, spec)
        check(pin(encode(pairs[spec[0]])) == PAIRS[i])
        counts = Counter()
        breakdown[spec[0]] = counts
        for q, x, r, f, c, entry, status in rows:
            counts[
                (
                    status
                    if status != "lexical_pass"
                    else "requires_replay" if x["path"] in built else "build_hold"
                )
            ] += 1
            check(q["example_id"] not in ids and r["project"] == project)
            ids.add(q["example_id"])
            if status == "lexical_pass" and x["path"] in built:
                check(built[x["path"]]["source"] == f["sha256"])
                tasks[x["path"]].append((q, x))
    grants = pin(encode(pairs))
    engine = pin(
        encode(
            [
                pin(Path(m).read_bytes())
                for m in (
                    __file__,
                    audit.__file__,
                    original.__file__,
                    link.__file__,
                    link.ej.__file__,
                    rr.__file__,
                )
            ]
            + [
                original.HARNESS_DIGEST,
                b.eb.ea.RUNTIME,
                b.eb.cache.LIBRARY,
                project,
                original.FLAGS[project],
            ]
        )
    )
    receipts = t.directory(
        private, "project-checks-" + pin(encode([engine, lane, inventory, grants]))
    )
    print(project, len(tasks), sum(map(len, tasks.values())), flush=True)

    def one(path):
        guard()
        h = built[path]["source"]
        raw = t.read(origin, h)
        check(pin(raw) == h)
        wanted = original.targets(raw, tasks[path])
        if not wanted:
            return dict(status="header", ok=[])
        req = "\n".join(f"{stop} {v[1]}" for stop, v in sorted(wanted.items()))
        request = req.encode() + b"\0" + raw[: max(wanted)]
        key = pin(encode([path, pin(request)])) + ".json"
        if (receipts / key).exists():
            rec = json.loads(t.read(receipts, key))
            check(
                rec["request"] == pin(request)
                and rec["source"] == h
                and rec["engine"] == engine
            )
            check(set(rec["ok"]) <= {v[-1] for v in wanted.values()})
            return rec
        args = original.command(private, root / "library", project, path)
        out = rr.call(args, request)
        guard()
        if out is None:
            return dict(status="timeout", ok=[])
        if out.returncode or out.stderr or not out.stdout.endswith(b"COMPLETE\n"):
            diagnostic = encode(
                dict(
                    stdout=out.stdout.decode(errors="replace"),
                    stderr=out.stderr.decode(errors="replace"),
                    code=out.returncode,
                )
            )
            t.put(receipts, "failure-" + pin(diagnostic) + ".json", diagnostic)
            return dict(status="compiler", ok=[], diagnostic=pin(diagnostic))
        ok = rr.compare(out.stdout, wanted)
        rec = dict(
            source=h,
            engine=engine,
            request=pin(request),
            output=pin(out.stdout),
            status="ok" if len(ok) == len(tasks[path]) else "partial",
            ok=ok,
        )
        t.put(receipts, key, encode(rec))
        return rec

    paths = sorted(tasks)
    check(paths)
    first = one(paths[0])
    print(project, "first", first["status"], flush=True)
    check(first["status"] != "compiler")
    with ThreadPoolExecutor(6) as pool:
        results = {paths[0]: first}
        for i in range(1, len(paths), 6):
            guard()
            if time.monotonic() >= deadline:
                print(project, lane, "paused", len(results), len(paths), flush=True)
                return None
            part = paths[i : i + 6]
            results.update(zip(part, pool.map(one, part), strict=True))
    guard()
    digest = t.put(receipts, "outcome-" + pin(encode(results)) + ".json", encode(results))
    summary = dict(
        project=project,
        inventory=inventory,
        coverage=breakdown,
        lane=lane,
        engine=engine,
        grants=grants,
        library=inventory["matched_inventory"],
        receipt=digest,
        selected=len(ids),
        submitted=sum(map(len, tasks.values())),
        passed=sum(len(v["ok"]) for v in results.values()),
        files=dict(Counter(v["status"] for v in results.values())),
        uses=[],
        admitted=0,
    )
    t.put(receipts, "summary-" + digest + ".json", encode(summary))
    print(
        project,
        len(ids),
        summary["submitted"],
        summary["passed"],
        summary["files"],
        digest,
        flush=True,
    )
    return summary
