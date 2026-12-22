"""Incremental original proofs for the expanded locally reconstructed library."""

from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

from . import foundation_build as b, foundation_notation as notation, paired79
from . import project_owner as owner, extended_command as ext, transport as t
from .digest_offer import pin, encode, check

BUILD = "6574dfd3ed772ef99aab057a95d7dbfc6beee807ae1c9d0d621bf5e3418135ac"


def inventory(private, guard):
    origin, paths, targets, deps, _, reused, token = notation.plan(private, guard)
    root = t.private(private / ("notation81-" + token))
    raw = t.read(root, "progress-" + BUILD + ".json")
    check(pin(raw) == BUILD)
    result = json.loads(raw)
    check(result["finished"] and result["token"] == token and result["reused"] == len(reused))
    raw = t.read(root, "inventory.json")
    check(pin(raw) == result["verified"])
    built = json.loads(raw)
    check(built.keys() == deps.keys() and len(built) == result["matched"] == 99)
    check(reused.items() <= built.items())
    lib = t.private(root / "library")
    files = set()
    for path, item in built.items():
        guard()
        check(item["source"] == paths[path] and item["files"] == targets[path])
        check(t.read(root, pin(encode(path)) + ".json") == encode(item))
        for name, h in targets[path].items():
            sub = Path(path).parent
            check(pin(t.read(lib / sub, name)) == h)
            files.add(sub / name)
    check(len(files) == 594 and files == {
        q.relative_to(lib) for q in lib.rglob("*") if not q.is_dir()
        and not q.name.startswith(".pending-")
    })
    return lib, origin, paths, built, reused, deps


def run(private, guard, lane, seconds=180):
    check(lane in ("a", "b", "owner") and 0 < seconds <= 300)
    deadline = time.monotonic() + seconds
    lib, origin, paths, built, reused, deps = inventory(private, guard)
    trees = b.runtime(private, guard)
    (row,) = [r for r in paired79.BATCHES if r[1] == "Foundation"]
    rows, receipt = paired79.selected(private, guard, row)
    tasks = defaultdict(list)
    for q, x, _, file, _, _, status in rows:
        check(paths[x["path"]] == file["sha256"])
        if status == "lexical_pass" and x["path"] in built and x["path"] not in reused:
            tasks[x["path"]].append((q, x))
    check(len(tasks) == 8 and sum(map(len, tasks.values())) == 25)
    harness, expected = ((owner.HARNESS, owner.OWNER) if lane == "owner"
                         else (ext.HARNESS, ext.HARNESS_DIGEST))
    check(pin(harness.read_bytes()) == expected)
    token = pin(encode([BUILD, lane, receipt, expected, *[pin(Path(m).read_bytes()) for m in
                        (__file__, paired79.__file__, owner.__file__, ext.__file__)]]))
    dest = t.directory(private, "fcheck81-" + token)

    def one(path):
        guard()
        raw = t.read(origin, paths[path], 4 << 20)
        check(pin(raw) == paths[path])
        targets = ext.targets(raw, tasks[path])
        check(len(targets) == len(tasks[path]))
        names = {name: [typ, ax, uid] for _, name, typ, ax, uid in targets.values()}
        check(len(names) == len(targets) and all(n and not any(c.isspace() or c == "\0" for c in n)
                                                 for n in names))
        if lane == "owner":
            request = "\n".join(sorted(names)).encode()
        else:
            spans = "\n".join(f"{stop} {v[1]}" for stop, v in sorted(targets.items()))
            request = spans.encode() + b"\0" + raw[:max(targets)]
        module = path[:-5].replace("/", ".")
        key = pin(encode([token, path, pin(request)])) + ".json"
        if (dest / key).exists():
            h = json.loads(t.read(dest, key))["output"]
            data = t.read(dest, h)
            check(pin(data) == h)
        else:
            args = b.axel_build.command(trees, lib)
            args[args.index(str(b.native.rr.HARNESS_FILE))] = str(harness)
            result = b.native.rr.call(args + ["-s8192", "--run", "/Replay.lean", module], request)
            guard()
            if result is None:
                return dict(status="timeout", ok=[])
            if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
                diag = encode(dict(code=result.returncode, out=pin(result.stdout), err=pin(result.stderr)))
                return dict(status="compiler", ok=[], diagnostic=t.put(dest, "diag-" + pin(diag), diag))
            data = result.stdout
            t.put(dest, pin(data), data)
        if lane == "owner":
            (imports,) = [json.loads(line[8:]) for line in data.splitlines() if line.startswith(b"IMPORTS ")]
            check("Batteries.Tactic.OpenPrivate" not in imports)
            info = owner.parse(data, names, module, built)
        else:
            info = dict(output=pin(data), ok=b.native.rr.compare(data, targets))
        rec = dict(info, source=paths[path], request=pin(request),
                   status="ok" if len(info["ok"]) == len(names) else "partial")
        t.put(dest, key, encode(rec))
        return rec

    outcomes = {}
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(tasks), 4):
            guard()
            if time.monotonic() >= deadline:
                break
            group = sorted(tasks)[i:i+4]
            outcomes.update(zip(group, pool.map(one, group), strict=True))
    raw = encode(outcomes)
    report = dict(engine=token, lane=lane, grant=pin(encode(receipt)), build=BUILD,
                  finished=len(outcomes) == len(tasks), submitted=25,
                  passed=sum(len(v["ok"]) for v in outcomes.values()),
                  statuses=dict(Counter(v["status"] for v in outcomes.values())),
                  inventory=t.put(dest, pin(raw) + ".json", raw), admitted=0,
                  uses=[], training_authorization=False, release=False)
    guard()
    return report, t.put(dest, pin(encode(report)) + ".json", encode(report))
