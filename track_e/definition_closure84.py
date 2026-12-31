"""Review definition-only imports with both positive controls and local replay."""

from collections import Counter
from pathlib import Path
import json
import re
from . import closure83 as prior, definition_check84 as replay, review81 as v, transport as t
from .digest_offer import check, encode, pin

HARNESS = "63d8a39478dc89803db9d24d14ef47683addf0d62746163388270af9903eef42"


def supported(groups, built):
    tasks = {item["id"]: (path, name) for path, group in groups.items()
             if path in built for name, item in group.items()}
    check(len(tasks) == len(set(tasks.values())) == 71)
    return tasks


def traverse(private, guard, lane):
    check(lane in ("a", "b"))
    lib, base, paths, built, _, deps = v.notation_check.inventory(private, guard)
    blocked = prior.controls(private, guard, base, paths)
    tasks = supported(replay.inputs(private, guard), built)
    names = [n for _, n in blocked]
    order = sorted(tasks, reverse=lane == "b")
    modules = sorted((k[:-5].replace("/", ".") for k in built), reverse=lane == "b")
    lines = []
    for key, name in blocked + [tasks[k] for k in order]:
        check(key in built and not re.search(r"[\s\x00]", name))
        lines.append(key[:-5].replace("/", ".") + " " + name)
    request = "\n".join(names + lines).encode()
    harness = Path(__file__).with_name("DefinitionClosure437.lean")
    check(pin(harness.read_bytes()) == HARNESS)
    b = v.notation_check.b
    args = b.axel_build.command(b.runtime(private, guard), lib)
    args[args.index(str(b.native.rr.HARNESS_FILE))] = str(harness)
    guard()
    result = b.native.rr.call(args + ["-s8192", "--run", "/Replay.lean", *modules], request)
    guard()
    check(result is not None)
    if result.returncode or result.stderr:
        t.put(private, "dclosure84-failure-" + pin(result.stdout + result.stderr), result.stdout + result.stderr)
        raise ValueError("isolated closure check failed")
    rows = result.stdout.splitlines()
    check(rows.pop() == b"COMPLETE" and len(rows) == 73)
    parsed = [json.loads(row) for row in rows]
    for count, hit, unknown in parsed:
        check(type(count) is int and count > 0 and type(hit) is bool and type(unknown) is bool)
    check(all(row[1] for row in parsed[:2]))
    report = dict(build=v.notation_check.BUILD, harness=HARNESS, lane=lane,
                  targets=pin(encode(tasks)), request=pin(request), output=pin(result.stdout),
                  records=pin(encode(dict(zip(order, parsed[2:])))), controls=parsed[:2], uses=[])
    for h, raw in ((report["records"], encode(dict(zip(order, parsed[2:])))),
                   (report["output"], result.stdout), (pin(encode(report)), encode(report))):
        t.put(private, "dclosure84-" + h, raw)
    print(lane, pin(encode(report)), report["records"], report["controls"],
          Counter((hit, unknown) for _, hit, unknown in parsed[2:]), flush=True)


LANES = {"a": "ecab5a405c72bfffb28fc855bff967b4d1775f9937bec8b8128aaada758a0c88",
         "b": "4083d052dc51dd7165a4a16063d9f6046058074e419645f2def4cae45df5cb29"}


def readback(private, tasks):
    results = []
    for lane, digest in LANES.items():
        def read(h):
            raw = t.read(private, "dclosure84-" + h)
            check(pin(raw) == h)
            return raw
        report = json.loads(read(digest))
        check(report["build"] == v.notation_check.BUILD and report["lane"] == lane)
        check(report["harness"] == HARNESS and report["targets"] == pin(encode(tasks)))
        lines = read(report["output"]).splitlines()
        check(lines.pop() == b"COMPLETE" and len(lines) == len(tasks) + 2)
        values = [json.loads(line) for line in lines]
        check(values[:2] == report["controls"] == [[1, True, False], [3, True, False]])
        order = sorted(tasks, reverse=lane == "b")
        result = dict(zip(order, values[2:]))
        check(encode(result) == read(report["records"]))
        results.append(result)
    check(results[0] == results[1])
    return results[0]
