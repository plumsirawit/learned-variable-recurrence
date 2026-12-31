"""Screening33 replay using the local native_replay protocol with new software and data pins."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import time
from . import link88 as link, build87 as audit, project_build as b
from . import project_replay as original, transport as t, released_replay as rr
from .digest_offer import check, pin, encode

from . import prepare87, rights88

GROUPS = {"Nyll": [3], "DifferentialGeometry": [0, 1, 2]}
PAIRS = [
    "715af9214c53794ac82e0d0f70d7a4114042c5cc29477f8bf0cb58c08981e62a",
    "b458a8d5beb4181b0662c859662fb9e16183fd93b320fa7cef3db318a9556bb2",
    "d166ec895d08c5ee885943466c0b2f0c6781027e968df8d8d82fb2f65da9015c",
    "417cb43ba0022deef0e11c21a13ca868d155b3e2575a0f130730aa54eaf9fcae",
]
RIGHTS = "dd706956f0f5ffeedec8f7007b859f47426c36dbad9b24ffdb105b4a8e5ca033"
REGISTRY = pin(encode([rights88.COVERAGE, RIGHTS, link.REGISTER, PAIRS]))


def library(private, guard, project):
    guard()
    check(project in GROUPS)
    registry = prepare87.manifest()
    for k, h in registry["software"].items():
        check(pin(Path(__file__).with_name(k).read_bytes()) == h)
    check(pin(t.read(private, "runtime87.json")) == registry["runtime"])
    raw = (audit.rec.ROOT / "coverage87.json").read_bytes()
    check(pin(raw) == rights88.COVERAGE)
    lane = "n" if project == "Nyll" else "g"
    (receipt,) = json.loads(raw)["builds"][lane]["reports"]
    origin, idx, expected, deps, base, reused, token = audit.plan(private, guard, project)
    check(registry["inputs"][project]["plan"]["token"] == token)
    root = t.private(private / ("verified87-" + token))
    progress = t.read(root, "progress-" + receipt["report"] + ".json")
    check(pin(progress) == receipt["report"])
    report = json.loads(progress)
    check(report["finished"] and not report["failures"] and not report["uses"])
    check(report["token"] == token and report["project"] == project)
    check(pin(t.read(root, "inventory.json")) == report["verified"])
    if project == audit.GEO:
        review = (audit.rec.ROOT / "rights88.json").read_bytes()
        check(pin(review) == RIGHTS)
        data = json.loads(review)
        check(data["reviewer"] == pin(Path(rights88.__file__).read_bytes()))
        evidence = private / ("geometry-rights88-" + pin(encode([rights88.REVIEW, data["reviewer"]])))
        records = t.read(evidence, "index.json")
        check(pin(records) == data["index"] and not data["uses"])
        index = json.loads(records)
        for path in deps:
            rec = index[path]
            check(rec["local"] and rec["source"] == idx[path] and rec["status"] != "hold")
            if rec["header"]:
                check(pin(t.read(evidence, rec["header"])) == rec["header"])
    lib = t.private(root / "library")
    inventory = t.read(root, "inventory.json")
    built = json.loads(inventory)
    check(
        encode(built) == inventory
        and built.keys() == deps.keys()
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
                b.FLAGS[project],
            ]
        )
    )
    receipts = t.directory(
        private, "project-checks-" + pin(encode([engine, lane, inventory, grants]))
    )
    t.put(private, f"cursor88-{project}-{lane}.json", encode(dict(
        directory=receipts.name, tasks=len(tasks), engine=engine, grants=grants, uses=[])))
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

    paths = sorted(tasks, reverse=lane == "b")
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
