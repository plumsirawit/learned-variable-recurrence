"""Recheck the first private export against pinned local Lean and original source prefixes."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time

from track_e import prepare87
from . import formalmath_subset as fm
from .formalmath_subset import (
    PRIVATE,
    OUT,
    guard,
    reserve,
    require,
    sha,
    encode,
    pin,
    t,
    replay,
)

EXPORT = "b88bc91f9bdc121cec0f4c1ef7e06aab13fdebf4592378d1aaadeadbf2ba713b"


def order(path):
    data = json.dumps(
        [fm.SALT, fm.REV, path], ensure_ascii=False, separators=(",", ":")
    )
    return pin(data.encode()), path


# Hashes of the original five build inputs at E decd7db. Read as data only.
BUILD = [
    "6707c0fd6fd509baa489e6bb17585087c3373a15d1ad224b284edbd2c865bc6e",
    "62417b2b227c0aaefad92da70adfbf6e08557aab00f5ac3333c71cee33085642",
    "9d8a3252166629d34f354b921db6226174e7f63d0185d658bbcd6eadd59df36f",
    "877ab4f4524a4287856e036289cf772b637e1dbea8905e7cd579723e1e31e206",
    "1a80c1c593e9f9ba446cddb1b0409de5e886b92ac161ae5d05121d55bb5514d9",
]


def frozen_library():
    legacy = replay.legacy
    sources, expected, deps, _ = legacy.plan(PRIVATE, guard)
    v, _, _ = legacy.logic.index(PRIVATE, guard)
    (item,) = legacy.ci.candidates(PRIVATE, guard, "infenv")
    token = pin(
        encode(
            [
                v["environment"]["library"],
                item[0]["environment"]["library"],
                {k: h for k, (_, h) in sources.items()},
                expected,
                deps,
                BUILD,
            ]
        )
    )
    root = t.private(PRIVATE / ("legacy-" + token))
    report = t.read(root, "progress-" + replay.REGISTRY + ".json")
    require(pin(report) == replay.REGISTRY)
    r = json.loads(report)
    require(r["finished"] and not r["pilot"] and r["token"] == token)
    raw = t.read(root, "inventory.json")
    require(pin(raw) == r["verified"])
    built = json.loads(raw)
    require(len(built) == 24 and built.keys() <= deps.keys())
    lib = t.private(root / "library")
    members = set()
    for path, row in built.items():
        guard()
        require(set(deps[path]) <= built.keys() and sources[path][1] == row["source"])
        require(
            t.read(root, pin(encode(path)) + ".json") == encode(row)
            and row["files"] == expected[path]
        )
        for name, h in expected[path].items():
            rel = Path(path).parent / name
            require(pin(t.read(lib / rel.parent, name)) == h)
            members.add(rel)
    require(
        {
            f.relative_to(lib)
            for f in lib.rglob("*")
            if not f.is_dir() and not f.name.startswith(".pending-")
        }
        == members
    )
    (origin,) = {sources[k][0] for k in built}
    return (
        root,
        built,
        dict(token=token, registry=replay.REGISTRY, matched_inventory=pin(raw)),
        origin,
    )


def run(label):
    start = time.monotonic()
    guard()
    record = (OUT / "fm_export3.json").read_bytes()
    require(pin(record) == EXPORT)
    doc = json.loads(record)
    require(sha(Path(fm.__file__)) == doc["implementation"])
    clean = t.private(PRIVATE / "fm-reload-3")
    require(fm.recount(clean, doc["package"]) == doc["counts"])
    files, plan, tasks = fm.bind()
    require(pin(encode(plan)) == doc["package"])
    require(all(t.read(clean, k) == v for k, v in files.items()))
    paths = sorted(tasks, key=order)[:16]
    require(len(paths) == doc["counts"]["modules"] == 13)
    runtime = prepare87.runtime(PRIVATE, guard)
    root, built, inventory, origin = frozen_library()
    require(set(paths) <= built.keys())
    key = pin(
        encode(
            [
                EXPORT,
                runtime,
                inventory,
                paths,
                replay.original.HARNESS_DIGEST,
                sha(Path(__file__)),
                sha(Path(replay.rr.__file__)),
            ]
        )
    )
    dest = t.directory(PRIVATE, "fm-proof-" + key)
    print("ready", len(paths), flush=True)

    def one(path):
        guard()
        raw = t.read(origin, built[path]["source"])
        require(pin(raw) == built[path]["source"])
        rows = tasks[path]
        for q, x in rows:
            a, b = x["offsets"]
            require(pin(raw[a:b]) == x["declaration"])
        wanted = replay.original.targets(raw, rows)
        require(len(wanted) == len(rows))
        head = "\n".join(f"{stop} {v[1]}" for stop, v in sorted(wanted.items()))
        request = head.encode() + b"\0" + raw[: max(wanted)]
        name = pin(encode([key, path, pin(request)])) + ".json"
        if (dest / name).exists():
            evidence = json.loads(t.read(dest, name))
        else:
            args = replay.original.command(PRIVATE, root / "library", fm.PROJECT, path)
            result = replay.rr.call(args, request)
            guard()
            if result is None:
                return dict(status="timeout", passed=0, total=len(rows))
            if (
                result.returncode
                or result.stderr
                or not result.stdout.endswith(b"COMPLETE\n")
            ):
                t.put(
                    dest,
                    "failed-" + label + "-" + name,
                    encode([result.returncode, pin(result.stdout), pin(result.stderr)]),
                )
                return dict(status="compiler", passed=0, total=len(rows))
            evidence = dict(output=pin(result.stdout), request=pin(request))
            t.put(dest, evidence["output"], result.stdout)
            t.put(dest, name, encode(evidence))
        stdout = t.read(dest, evidence["output"])
        require(
            pin(stdout) == evidence["output"]
            and pin(request) == evidence["request"]
            and stdout.endswith(b"COMPLETE\n")
        )
        ok = replay.rr.compare(stdout, wanted)
        complete = ok == sorted(q["example_id"] for q, x in rows)
        return dict(
            evidence=evidence,
            status="ok" if complete else "partial",
            passed=len(ok),
            total=len(rows),
        )

    results = {}
    with ThreadPoolExecutor(3) as pool:
        for i in range(0, len(paths), 3):
            guard()
            if time.monotonic() - start >= 230:
                break
            group = paths[i : i + 3]
            results.update(zip(group, pool.map(one, group), strict=True))
    guard()
    data = encode(results)
    h = t.put(dest, "sample-" + pin(data) + ".json", data)
    submitted = sum(r["total"] for r in results.values())
    passed = sum(r["passed"] for r in results.values())
    return dict(
        export=EXPORT,
        runtime=runtime,
        key=key,
        receipt=h,
        modules=Counter(r["status"] for r in results.values()),
        selected=len(paths),
        completed=len(results),
        submitted=submitted,
        passed=passed,
        unmatched=submitted - passed,
        pending=sum(map(len, tasks.values())) - submitted,
        admitted=0,
        release=False,
        training=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    file = OUT / ("fm_replay" + label + ".json")
    require(not file.exists())
    with reserve("eo_fmreplay", 310, 4):
        result = run(label)
        guard()
        with file.open("x") as out:
            json.dump(result, out, sort_keys=True, indent=2)
            out.write("\n")
