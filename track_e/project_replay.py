"""One fresh isolated Lean replay by original module, with immutable per-file receipts."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
from . import project_link as link, project_audit as audit, project_build as b
from . import economics_build as eb, transport as t, released_replay as rr
from .digest_offer import check, pin, encode

HARNESS = Path(__file__).with_name("Project436.lean")
HARNESS_DIGEST = "40d2fe693825810759a81436b1166c88707ac2fa11081db8488fa90744e236b9"
GROUPS = {"MathFinLib": [0], "DifferentialGeometry": [1, 3], "Nyll": [2, 4, 5]}


def command(private, library, project, path):
    check(pin(HARNESS.read_bytes()) == HARNESS_DIGEST)
    check(re.fullmatch(project + r"/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean", path))
    args = eb.command(private, library)
    args[args.index(str(rr.HARNESS_FILE))] = str(HARNESS)
    check(args[-len(eb.FLAGS) :] == eb.FLAGS)
    return (
        args[: -len(eb.FLAGS)]
        + b.FLAGS[project]
        + ["-s8192", "--run", "/Replay.lean", path[:-5].replace("/", ".")]
    )


def run(private, guard, project, lane):
    check(lane in ("a", "b"))
    root, built, inventory = audit.audit(private, guard, project, "a")
    origin = private / ("upstream-" + b.src.PROJECTS[project][1])
    pairs = {}
    tasks = defaultdict(list)
    ids = set()
    for i in GROUPS[project]:
        spec = [*link.pi.SCOPES, link.RECOVERED][i]
        rows, pairs[spec[0]] = link.linked(private, guard, spec)
        for q, x, r, f, c, entry, status in rows:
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
                    link.__file__,
                    link.ej.__file__,
                    rr.__file__,
                )
            ]
            + [HARNESS_DIGEST, b.eb.ea.RUNTIME, b.eb.cache.LIBRARY, project, b.FLAGS[project]]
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
        args = command(private, root / "library", project, path)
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
        results = dict(zip(paths, [first, *pool.map(one, paths[1:])], strict=True))
    guard()
    digest = t.put(receipts, "outcome-" + pin(encode(results)) + ".json", encode(results))
    summary = dict(
        project=project,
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
