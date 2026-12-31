"""Guarded replay and ownership checks for the pre-module 4.29 packages."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

from . import axel_build as build, paired79 as grants, project_owner as owner
from . import extended_command as ext, released_replay as rr, transport as t
from .digest_offer import check, pin, encode


def library(private, guard, project, digest):
    sources, expected, deps, token = build.plan(private, guard, project, "wide")
    root = t.private(private / ("axel-" + token))
    raw = t.read(root, "progress-" + digest + ".json")
    check(pin(raw) == digest)
    report = json.loads(raw)
    check(report["finished"] and not report["pilot"] and report["token"] == token)
    blob = t.read(root, "inventory.json")
    check(pin(blob) == report["verified"])
    built = json.loads(blob)
    check(len(built) == report["matched"] and built.keys() <= deps.keys())
    lib = t.private(root / "library")
    files = set()
    for path, rec in built.items():
        guard()
        check(set(deps[path]) <= built.keys() and rec["source"] == sources[path][1])
        check(t.read(root, pin(encode(path)) + ".json") == encode(rec))
        check(rec["files"] == expected[path])
        for name, h in rec["files"].items():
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
    return lib, built, sources, deps


def closure(path, deps):
    reached = set()
    stack = [path]
    while stack:
        name = stack.pop()
        if name not in reached:
            reached.add(name)
            stack.extend(deps[name])
    return reached


def owners(raw, wanted, path, built, deps):
    module = path[:-5].replace("/", ".")
    info = owner.parse(raw, wanted, module, built)
    (imports,) = [
        json.loads(line[8:]) for line in raw.splitlines() if line.startswith(b"IMPORTS ")
    ]
    native = {name.replace(".", "/") + ".lean" for name in imports}
    # A package may have multiple top-level namespaces.
    actual = native.intersection(built)
    check(actual == closure(path, deps))
    return dict(info, native=sorted(actual))


def run(private, guard, project, digest, lane, seconds=375):
    check(lane in ("a", "b", "owner") and 0 < seconds <= 420)
    deadline = time.monotonic() + seconds
    lib, built, sources, deps = library(private, guard, project, digest)
    engines = build.trees(private, guard)
    tasks = defaultdict(list)
    records = {}
    coverage = {}
    all_ids = set()
    groups = [row for row in grants.BATCHES if row[1] == project]
    if project == "ExactOverlaps":
        groups.insert(0, grants.e.EXPANSION)
    for row in groups:
        counts = Counter()
        rows, receipt = grants.selected(private, guard, row)
        records[row[0]] = pin(encode(receipt))
        for q, x, r, f, c, entry, state in rows:
            uid = q["example_id"]
            check(uid not in all_ids and r["project"] == project)
            all_ids.add(uid)
            path = x["path"]
            check(sources[path][1] == f["sha256"])
            if state == "lexical_pass":
                if path in built:
                    tasks[path].append((q, x))
                else:
                    state = "build_hold"
            counts[state] += 1
        coverage[row[0]] = dict(counts)
    harness, code = (
        (owner.HARNESS, owner.OWNER) if lane == "owner" else (ext.HARNESS, ext.HARNESS_DIGEST)
    )
    check(pin(harness.read_bytes()) == code and tasks)
    engine = pin(
        encode(
            [
                project,
                digest,
                lane,
                records,
                code,
                build.e.RUNTIME429,
                build.smoke.COPIES["expansion"],
                [
                    pin(Path(f).read_bytes())
                    for f in (
                        __file__,
                        grants.__file__,
                        ext.__file__,
                        owner.__file__,
                        rr.__file__,
                    )
                ],
            ]
        )
    )
    folder = t.directory(private, "axel-check-" + engine)
    print(project, lane, len(tasks), sum(len(v) for v in tasks.values()), engine, flush=True)

    def one(path):
        guard()
        origin, h = sources[path]
        raw = t.read(origin, h, 4 << 20)
        check(pin(raw) == h)
        wanted = ext.targets(raw, tasks[path])
        if not wanted:
            return dict(status="header", ok=[])
        by_name = {name: [typ, ax, uid] for span, name, typ, ax, uid in wanted.values()}
        check(
            len(by_name) == len(wanted)
            and all(name and not any(c.isspace() or c == "\0" for c in name) for name in by_name)
        )
        if lane == "owner":
            request = "\n".join(sorted(by_name)).encode()
        else:
            req = "\n".join(f"{stop} {v[1]}" for stop, v in sorted(wanted.items()))
            request = req.encode() + b"\0" + raw[: max(wanted)]
        key = pin(encode([engine, path, h, pin(request)])) + ".json"
        if (folder / key).exists():
            rec = json.loads(t.read(folder, key))
            data = t.read(folder, rec["output"])
            check(pin(data) == rec["output"])
        else:
            args = build.command(engines, lib)
            args[args.index(str(rr.HARNESS_FILE))] = str(harness)
            module = path[:-5].replace("/", ".")
            result = rr.call(args + ["-s8192", "--run", "/Replay.lean", module], request)
            guard()
            if result is None:
                return dict(status="timeout", ok=[])
            if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
                diag = encode(
                    dict(
                        code=result.returncode,
                        stdout=pin(result.stdout),
                        stderr=pin(result.stderr),
                    )
                )
                return dict(
                    status="compiler", ok=[], diagnostic=t.put(folder, "diag-" + pin(diag), diag)
                )
            data = result.stdout
            t.put(folder, pin(data), data)
        if lane == "owner":
            info = owners(data, by_name, path, built, deps)
        else:
            info = dict(ok=rr.compare(data, wanted), output=pin(data))
        item = dict(
            info,
            status="ok" if len(info["ok"]) == len(tasks[path]) else "partial",
            request=pin(request),
            source=h,
            engine=engine,
        )
        t.put(folder, key, encode(item))
        return item

    paths = sorted(tasks)
    results = {}
    with ThreadPoolExecutor(6) as pool:
        for i in range(0, len(paths), 6):
            guard()
            if time.monotonic() >= deadline:
                break
            batch = paths[i : i + 6]
            results.update(zip(batch, pool.map(one, batch), strict=True))
            if i == 0:
                check(any(v["status"] in ("ok", "partial") for v in results.values()))
    guard()
    raw = encode(results)
    receipt = t.put(folder, "outcome-" + pin(raw) + ".json", raw)
    report = dict(
        project=project,
        lane=lane,
        engine=engine,
        build=digest,
        grants=records,
        coverage=coverage,
        selected=len(all_ids),
        submitted=sum(map(len, tasks.values())),
        files=len(tasks),
        finished=len(results) == len(tasks),
        receipt=receipt,
        outcomes=dict(Counter(r["status"] for r in results.values())),
        passed=sum(len(r["ok"]) for r in results.values()),
        uses=[],
        admitted=0,
    )
    data = encode(report)
    print(
        project,
        lane,
        report["finished"],
        report["submitted"],
        report["passed"],
        report["outcomes"],
        t.put(folder, "summary-" + pin(data) + ".json", data),
        flush=True,
    )
    return report
