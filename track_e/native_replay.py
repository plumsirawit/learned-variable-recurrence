"""Offline verification of expanded modules and paired proof replay. No admission."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import time
from . import native_link as link, native_build as audit, project_build as b
from . import project_replay as original, transport as t, released_replay as rr
from .digest_offer import check, pin, encode

GROUPS = {"Nyll": [4], "DifferentialGeometry": [0, 1, 2, 3]}
PAIRS = [
    "2ffb97ab10a981df31f565d360b06df24263e6179be147a9a5ae4fecb4f93a58",
    "489caeba7de02308296036c8e25c3a8649ea42a3914ebe936e0833c9e3abaa3e",
    "0776fa73425af74d7cb9a9d00274395680ff84e98a13b50962bf99a76def8220",
    "400fe07ad847b84d564efd501b84fdceee05e67d633bad607606b989976748b3",
    "c76d932bdb096311616b0450afc21791000dd059582e9ea0a27c342ca6bc2b93",
]
REGISTRY = "2dca8473645be25d35c01892672887e0a59b450a8c6a96bb1593945c57f5f760"


def library(private, guard, project):
    raw = (Path(__file__).resolve().parents[1] / "reports/track_e/native73.json").read_bytes()
    check(pin(raw) == REGISTRY and project in GROUPS)
    for k, h in json.loads(raw)["software"].items():
        check(pin(Path(__file__).with_name(k).read_bytes()) == h)
    origin, idx, expected, deps, base, reused, token = audit.plan(private, guard, project)
    root = t.private(private / ("extension-" + token))
    lib = t.private(root / "library")
    inventory = t.read(root, "inventory.json")
    built = json.loads(inventory)
    check(
        encode(built) == inventory
        and built.keys() <= deps.keys()
        and reused.items() <= built.items()
    )
    files = set()
    for path, doc in built.items():
        guard()
        check(
            set(deps[path]) <= built.keys()
            and doc["source"] == idx[path]
            and doc["files"] == expected[path]
        )
        check(t.read(root, pin(encode(path)) + ".json") == encode(doc))
        for name, h in expected[path].items():
            rel = Path(path).parent / name
            check(pin(t.read(lib / rel.parent, name)) == h)
            files.add(rel)
    check(
        files
        == {
            f.relative_to(lib)
            for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
    )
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
        spec = link.wave.SCOPES[i]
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
                b.FLAGS[project],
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
        wanted = rr.targets(raw, tasks[path])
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
