"""Independent compiled-owner checks for the five extension grants."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json, time
from pathlib import Path
from . import (
    native_link as link,
    native_replay as replay,
    project_owner as old,
    project_replay as pr,
)
from . import economics_assets as ea, transport as t, project_receipts as receipts
from .project_owner import OWNER, HARNESS, parse
from .digest_offer import pin, check, encode


def paired(private, guard, project, pins):
    check(project in replay.GROUPS and len(pins) == 2)
    ids = []
    summaries = []
    for lane, digest in zip(("a", "b"), pins, strict=True):
        raw = t.read(private, f"dual74-{project}-{lane}.json")
        check(pin(raw) == digest)
        a = json.loads(raw)
        check(
            a["lane"] == lane
            and a["project"] == project
            and a["inventory"]["registry"] == replay.REGISTRY
        )
        counts = {
            k: dict(
                counts=dict(requires_replay=c.get("requires_replay", 0)),
                selected=sum(c.values()),
            )
            for k, c in a["coverage"].items()
        }
        data = dict(project_builds={project: a["inventory"]}, coverage={project: counts})
        ids.append(receipts.verify(private, guard, data, a))
        summaries.append(a)
    receipts.same(*summaries)
    check(ids[0] == ids[1])
    return summaries[0], ids[0]


def notices(private, project, r):
    if project == "DifferentialGeometry":
        old.notices(private, project, r)
        return
    check(project == r["project"] == "Nyll" and r["teacher"] is None and not r["uses"])
    deps = r["dependency_notices"]
    check(pin(encode(deps)) == ea.DEPS)
    for v in deps.values():
        check(v["license"] in ("Apache-2.0", "MIT") and not v["uses"])
        check(pin(t.read(private / "econ_sources", v["notice"])) == v["notice"])
    check(
        r["root_notice_sha256"]
        == pin(r["root_notice"].encode())
        == "639d0387cdd87947a0e49193c5806bd111b47b8e5c1bdfea6619e08f861c1c97"
    )
    check(
        r["dependency_review"]
        == "5f2efe11a9c22a07a2db119c9c89adc53cfac85f013c17e8a528dd4c05e826b3"
    )
    check(
        r["native_import_closure"]
        == "ccbe6e2f5935a27009453ebf559ba48fe44e3f60bc23b024df89553854038055"
    )


def run(private, guard, project, pins, seconds=350):
    check(0 < seconds <= 450)
    deadline = time.monotonic() + seconds
    previous, eligible = paired(private, guard, project, pins)
    root, built, inventory, origin = replay.library(private, guard, project)
    check(inventory == previous["inventory"])
    tasks = defaultdict(dict)
    grants = {}
    reviewed = set()
    for i in replay.GROUPS[project]:
        spec = link.wave.SCOPES[i]
        rows, pair = link.linked(private, guard, spec)
        check(pin(encode(pair)) == replay.PAIRS[i])
        grants[spec[0]] = pair
        for r in rows[0][4]["source_reviews"].values():
            notices(private, project, r)
            reviewed.update(r["files"])
        for q, x, r, f, c, entry, state in rows:
            uid = q["example_id"]
            if uid not in eligible:
                continue
            eligible.remove(uid)
            path = x["path"]
            check(state == "lexical_pass" and built[path]["source"] == f["sha256"])
            check(x["name"] not in tasks[path] and not any(ch.isspace() for ch in x["name"]))
            tasks[path][x["name"]] = [pin(encode(q["type"])), sorted(x["axioms"]), uid]
    check(not eligible and pin(encode(grants)) == previous["grants"])
    check(len(tasks) == previous["files"]["ok"])
    key = pin(
        encode(
            [
                project,
                OWNER,
                pins,
                *[
                    pin(Path(f).read_bytes())
                    for f in (
                        __file__,
                        old.__file__,
                        replay.__file__,
                        link.__file__,
                        receipts.__file__,
                    )
                ],
            ]
        )
    )
    folder = t.directory(private, "owners-" + key)

    def one(path):
        guard()
        wanted = tasks[path]
        marker = pin(encode([path, wanted])) + ".json"
        module = path[:-5].replace("/", ".")
        if (folder / marker).exists():
            item = json.loads(t.read(folder, marker))
            raw = t.read(folder, item["output"])
            check(parse(raw, wanted, module, built) == item)
            return item
        args = pr.command(private, root / "library", project, path)
        args[args.index(str(pr.HARNESS))] = str(HARNESS)
        check(args[-1] == module and pin(HARNESS.read_bytes()) == OWNER)
        result = pr.rr.call(args, "\n".join(sorted(wanted)).encode())
        guard()
        if result is None:
            return dict(ok=[], native=[], failure="timeout")
        if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
            diag = encode(
                dict(
                    stderr=result.stderr.decode(errors="replace"),
                    stdout=result.stdout.decode(errors="replace"),
                    code=result.returncode,
                )
            )
            t.put(folder, "failed-" + pin(diag) + ".json", diag)
            return dict(ok=[], native=[], failure="compiler")
        t.put(folder, pin(result.stdout), result.stdout)
        item = parse(result.stdout, wanted, module, built)
        t.put(folder, marker, encode(item))
        return item

    paths = sorted(tasks)
    first = one(paths[0])
    print(project, "first", len(first["ok"]), first.get("failure"), flush=True)
    check(first["ok"])
    with ThreadPoolExecutor(6) as pool:
        results = {paths[0]: first}
        for i in range(1, len(paths), 6):
            guard()
            if time.monotonic() >= deadline:
                print(project, "paused", len(results), len(paths), flush=True)
                return None
            part = paths[i : i + 6]
            results.update(zip(part, pool.map(one, part), strict=True))
    guard()
    raw = encode(results)
    digest = t.put(folder, "owners-" + pin(raw) + ".json", raw)
    missing = {path for v in results.values() for path in v["native"] if path not in reviewed}
    unreviewed = sum(
        len(v["ok"]) for v in results.values() if missing.intersection(v["native"])
    )
    counts = Counter(x.get("failure", "completed") for x in results.values())
    report = dict(
        project=project,
        key=key,
        receipt=digest,
        matched=sum(len(v["ok"]) for v in results.values()),
        files=dict(counts),
        unreviewed_modules=len(missing),
        affected=unreviewed,
        admitted=0,
        uses=[],
    )
    t.put(folder, "report-" + digest + ".json", encode(report))
    print(report, flush=True)
    return report
