"""Screening33 compiled owner checks. Source replay holds never enter this queue."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import time

from . import link88 as link, replay88 as replay, outcomes88
from . import project_owner as old, project_replay as pr
from . import transport as t, project_receipts as receipts
from .project_owner import OWNER, HARNESS, parse
from .digest_offer import pin, check, encode

EVIDENCE = {
    "Nyll": ("nyll88", "2443425aad938474b6d404cee8019d2ee85b3a3a7e61930108c2855fabf8c447"),
    "DifferentialGeometry": ("geometry88", "a4be886d6582fc8ebde1076faa39eaeb27863e1d50953bf8723d6e8d64feeba9"),
}


def paired(private, guard, project):
    name, digest = EVIDENCE[project]
    raw = (replay.audit.rec.ROOT / (name + ".json")).read_bytes()
    check(pin(raw) == digest and pin(HARNESS.read_bytes()) == OWNER)
    record = json.loads(raw)
    check(outcomes88.compare(private, guard, project, record["pins"]) == record)
    lane = "n" if project == "Nyll" else "g"
    raw = t.read(private, f"summary88-{lane}a.json")
    check(pin(raw) == record["pins"][0])
    a = json.loads(raw)
    counts = {k: dict(selected=sum(v.values()), counts=dict(
        requires_replay=v.get("requires_replay", 0))) for k, v in a["coverage"].items()}
    data = dict(project_builds={project: a["inventory"]}, coverage={project: counts})
    ids = receipts.verify(private, guard, data, a)
    check(pin(encode(sorted(ids))) == record["matched_ids"])
    return a, set(ids)


def run(private, guard, project, seconds=386):
    check(0 < seconds <= 450)
    deadline = time.monotonic() + seconds
    previous, eligible = paired(private, guard, project)
    root, built, inventory, origin = replay.library(private, guard, project)
    check(inventory == previous["inventory"])
    tasks = defaultdict(dict)
    grants = {}
    reviewed = set()
    for i in replay.GROUPS[project]:
        spec = link.SCOPES[i]
        rows, pair = link.linked(private, guard, spec)
        check(pin(encode(pair)) == replay.PAIRS[i])
        grants[spec[0]] = pair
        for r in rows[0][4]["source_reviews"].values():
            check(r["project"] == project and r["teacher"] is None and not r["uses"])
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
                EVIDENCE[project],
                *[
                    pin(Path(f).read_bytes())
                    for f in (
                        __file__,
                        old.__file__,
                        pr.__file__,
                        outcomes88.__file__,
                        link.cg.__file__,
                        replay.__file__,
                        link.__file__,
                        receipts.__file__,
                    )
                ],
            ]
        )
    )
    folder = t.directory(private, "owners-" + key)

    t.put(private, f"cursor91-{project}.json", encode(dict(
        key=key, tasks=len(tasks), submitted=previous["passed"], uses=[])))

    def one(path):
        guard()
        wanted = tasks[path]
        marker = pin(encode([path, wanted])) + ".json"
        module = path[:-5].replace("/", ".")
        if (folder / marker).exists():
            item = json.loads(t.read(folder, marker))
            check(len(item["output"]) == 64 and all(c in "0123456789abcdef" for c in item["output"]))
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
        outside_grant_modules=len(missing),
        submitted=previous["passed"],
        paired=EVIDENCE[project][1],
        dependency_rights_pending=True,
        training_authorization=False,
        release=False,
        affected=unreviewed,
        admitted=0,
        uses=[],
    )
    t.put(folder, "report-" + digest + ".json", encode(report))
    print(project, "matched", report["matched"], flush=True)
    return report
