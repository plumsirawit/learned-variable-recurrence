"""Bounded original and compiled checks on two separately pinned Lean environments."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

from . import axel_build as build, paired81 as grants, project_owner as owner
from . import extended_command as ext, released_replay as rr, transport as t
from .digest_offer import check, pin, encode

from . import axel_replay as original, math_research, notation_check, foundation_build

PIN = {
    "Foundation": "98fd9c67e6ab6d6843f680d2cb3951163efb346d21396425c462f134d722c7f9",
    "MathResearch": "b8f9058adb39d5a6f3cf338ebd1bea9f45cecb6af34215f81e065a17270116bb",
}


def run(private, guard, project, lane, seconds=385):
    check(project in PIN and lane in ("a", "b", "owner") and 0 < seconds <= 420)
    deadline = time.monotonic() + seconds
    if project == "Foundation":
        digest = notation_check.BUILD
        lib, origin, paths, built, _, deps = notation_check.inventory(private, guard)
        sources = {path: (origin, h) for path, h in paths.items()}
        engines = foundation_build.runtime(private, guard)
        row = grants.FOUNDATION
        runtime = build.smoke.COPIES["foundation"]
    else:
        digest = math_research.BUILD
        lib, built, sources, deps = original.library(private, guard, project, digest)
        engines = build.trees(private, guard)
        row = grants.RESEARCH
        runtime = build.smoke.COPIES["expansion"]
    tasks = defaultdict(list)
    records = {}
    coverage = {}
    all_ids = set()
    counts = Counter()
    rows, receipt = grants.selected(private, guard, row)
    check(pin(encode(receipt)) == PIN[project])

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
                runtime,
                [
                    pin(Path(f).read_bytes())
                    for f in (
                        __file__,
                        grants.__file__,
                        original.__file__, notation_check.__file__, math_research.__file__,
                        ext.__file__,
                        owner.__file__,
                        rr.__file__,
                    )
                ],
            ]
        )
    )
    folder = t.directory(private, "pairs81-" + engine)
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
            check(b"Batteries.Tactic.OpenPrivate" not in data if project == "Foundation" else True)
            info = original.owners(data, by_name, path, built, deps)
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
