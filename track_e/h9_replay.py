"""Additive H9 geometry replay using the local native_replay protocol with new software and data pins."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import time
from . import h9_link as link, build87 as audit, project_build as b
from . import project_replay as original, transport as t, released_replay as rr
from .digest_offer import check, pin, encode

from .replay88 import library, GROUPS

PAIRS = [
    "47da1d164398f680eb2f01fc572b3f965e35d2b9a8dc09d5288744e5e58cf5de",
    "98b4d1564a771eff318203212a932b6f32777c19b576f20835a8a157067bec5e",
    "9035bb66d6e2d30e67606361bdc762077fea12b766235a4142dfe4866ebf1261",
]


def run(private, guard, project, lane, seconds=375):
    check(project == audit.GEO)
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
                    link.hg.__file__,
                    Path(__file__).with_name("replay88.py"),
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
    t.put(
        private,
        f"cursorH9-{project}-{lane}.json",
        encode(
            dict(
                directory=receipts.name,
                tasks=len(tasks),
                engine=engine,
                grants=grants,
                uses=[],
            )
        ),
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

    paths = sorted(tasks, reverse=lane == "b")
    check(paths)
    check(time.monotonic() < deadline)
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
    digest = t.put(
        receipts, "outcome-" + pin(encode(results)) + ".json", encode(results)
    )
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
