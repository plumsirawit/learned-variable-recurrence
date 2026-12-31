"""Original source and owner checks on the locally closed AlphaCentauri modules."""

from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

from . import foundation_build as b, alpha_build84 as build, alpha_grants85 as grants
from . import project_owner as owner, extended_command as ext, transport as t
from .digest_offer import pin, encode, check

BUILD = "9c5092f4c76e540fc5e3161dce0ceaeefc24a8225494022dbe23e578e6d14f09"


def inventory(private, guard):
    origin, paths, targets, deps, parent, token = build.plan(private, guard)
    root = t.private(private / ("alpha84-" + token))
    raw = t.read(root, "progress-" + BUILD + ".json")
    check(pin(raw) == BUILD)
    result = json.loads(raw)
    check(result["finished"] and result["token"] == token)
    raw = t.read(root, "inventory.json")
    check(pin(raw) == result["verified"])
    built = json.loads(raw)
    check(built.keys() == deps.keys() and len(built) == result["matched"] == 19)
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
    check(len(files) == 114 and files == {
        q.relative_to(lib) for q in lib.rglob("*") if not q.is_dir()
        and not q.name.startswith(".pending-")
    })
    return lib, origin, paths, built, parent, deps


def run(private, guard, lane, seconds=180):
    check(lane in ("a", "b", "owner") and 0 < seconds <= 300)
    deadline = time.monotonic() + seconds
    lib, origin, paths, built, parent, deps = inventory(private, guard)
    trees = build.runtime(private, guard, parent)
    rows, receipt = grants.selected(private, guard)
    check(pin(encode(receipt)) == "3ac6735370f8d103a844805fcbae4d212d9c30096076286b9e2a8984f3e4ab65")
    check(len(rows) == 48 and sum(x["path"] in built for _, x, *_ in rows) == 16)
    tasks = defaultdict(list)
    for q, x, _, file, _, _, status in rows:
        check(paths[x["path"]] == file["sha256"])
        if status == "lexical_pass" and x["path"] in built:
            tasks[x["path"]].append((q, x))
    submitted = sum(map(len, tasks.values()))
    check(0 < len(tasks) <= 7 and 0 < submitted <= 16)
    harness, expected = ((owner.HARNESS, owner.OWNER) if lane == "owner"
                         else (ext.HARNESS, ext.HARNESS_DIGEST))
    check(pin(harness.read_bytes()) == expected)
    token = pin(encode([BUILD, lane, receipt, expected, *[pin(Path(m).read_bytes()) for m in
                        (__file__, grants.__file__, build.__file__, owner.__file__, ext.__file__)]]))
    dest = t.directory(private, "alphacheck85-" + token)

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
            for name in imports:
                if name.startswith("Foundation."):
                    check((parent / (name.replace(".", "/") + ".olean")).is_file())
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
                  finished=len(outcomes) == len(tasks), submitted=submitted,
                  passed=sum(len(v["ok"]) for v in outcomes.values()),
                  statuses=dict(Counter(v["status"] for v in outcomes.values())),
                  inventory=t.put(dest, pin(raw) + ".json", raw), admitted=0,
                  uses=[], training_authorization=False, release=False)
    guard()
    return report, t.put(dest, pin(encode(report)) + ".json", encode(report))
