"""Verify the second geometry cohort against the exact local compiled declarations."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import time

from . import h9_prefix as p
from .cpu_budget import reserve
from .custody_return import immutable
from .native87 import guard, sha, PRIVATE
from .shards import require
from .e_opt import OUT
from track_e import project_owner as owner, transport as t
from track_e.digest_offer import pin, encode

PINS = (
    "8a13a3f45cd24a7aeacd276233e8c4585260cba6aab240564550fcba66ba8f99",
    "6f2c2163025f4147e5206283f3ffe5b9bdb42ea94562bf8707335c5eba29174b",
)


def paired(plans, origin):
    engine = pin(encode([p.PLAN, sha(Path(p.__file__)), p.r.original.HARNESS_DIGEST]))
    previous = None
    for order, digest in zip("ab", PINS, strict=True):
        file = OUT / ("h9_prefix_" + order + "2.json")
        require(sha(file) == digest)
        summary = json.loads(file.read_bytes())
        require(
            summary["finished"]
            and summary["order"] == order
            and summary["engine"] == engine
        )
        require(
            summary["plan"] == p.PLAN
            and not summary["admitted"]
            and not summary["uses"]
        )
        folder = t.private(PRIVATE / ("h9-prefix-" + pin(encode([engine, order]))))
        require(
            json.loads(t.read(folder, "finished.json"))
            == {
                k: v
                for k, v in summary.items()
                if k not in ("prior", "setup_s", "slice_s", "attempt")
            }
        )
        raw = t.read(folder, "outcome-" + summary["outcomes"] + ".json")
        require(
            pin(raw) == summary["outcomes"] and (previous is None or previous == raw)
        )
        previous = raw
        outcomes = json.loads(raw)
        require(plans.keys() == outcomes.keys())
        tasks = {}
        for path, item in plans.items():
            guard()
            payload, wanted = p.request(t.read(origin, item["source"]), item)
            binding = pin(encode([engine, order, path, item, pin(payload)]))
            row = json.loads(t.read(folder, pin(encode(path)) + ".json"))
            require(row == dict(outcomes[path], binding=binding))
            p.verify_record(folder, row, binding, wanted, item["submitted"])
            expected = {v[1]: [v[2], v[3], v[4]] for v in wanted.values()}
            require(
                len(expected) == len(wanted)
                and sorted(v[-1] for v in expected.values()) == row["ok"]
            )
            if expected:
                tasks[path] = expected
        ids = [v[-1] for task in tasks.values() for v in task.values()]
        require(len(set(ids)) == len(ids) == summary["matched"] == 1790)
    return tasks


def run(label):
    start = time.monotonic()
    project, root, origin, plans = p.inputs()
    tasks = paired(plans, origin)
    inventory = json.loads(t.read(root, "inventory.json"))
    require(
        pin(encode(inventory))
        == json.loads((OUT / "h9_build1.json").read_bytes())["verified"]
    )
    require(sha(owner.HARNESS) == owner.OWNER)
    key = pin(encode([PINS, sha(Path(__file__)), owner.OWNER]))
    folder = t.directory(PRIVATE, "h9-compiled-" + key)
    require(not (folder / "finished.json").exists())
    t.put(
        PRIVATE,
        "h9-compiled-cursor.json",
        encode(dict(key=key, tasks=len(tasks), uses=[])),
    )

    def one(path):
        guard()
        expected = tasks[path]
        module = path[:-5].replace("/", ".")
        name = pin(encode([path, expected])) + ".json"
        if not (folder / name).exists():
            args = owner.pr.command(PRIVATE, root / "library", project, path)
            args[args.index(str(owner.pr.HARNESS))] = str(owner.HARNESS)
            require(args[-1] == module and sha(owner.HARNESS) == owner.OWNER)
            result = owner.pr.rr.call(args, "\n".join(sorted(expected)).encode())
            guard()
            if (
                result is None
                or result.returncode
                or result.stderr
                or not result.stdout.endswith(b"COMPLETE\n")
            ):
                failure = "timeout" if result is None else "compiler"
                if result is not None:
                    evidence = encode(
                        [result.returncode, pin(result.stderr), pin(result.stdout)]
                    )
                    t.put(folder, "failure-" + pin(evidence), evidence)
                return dict(ok=[], native=[], failure=failure)
            doc = owner.parse(result.stdout, expected, module, inventory)
            require(t.put(folder, doc["output"], result.stdout) == doc["output"])
            t.put(folder, name, encode(doc))
        doc = json.loads(t.read(folder, name))
        require(
            owner.parse(t.read(folder, doc["output"]), expected, module, inventory)
            == doc
        )
        require(doc["ok"] == sorted(v[-1] for v in expected.values()))
        return doc

    paths = sorted(tasks)
    ready = time.monotonic()
    require(ready < start + 260)
    print("paired", len(paths), flush=True)
    results = {paths[0]: one(paths[0])}
    require(results[paths[0]]["ok"])
    with ThreadPoolExecutor(6) as pool:
        for i in range(1, len(paths), 6):
            guard()
            if time.monotonic() >= start + 386:
                break
            batch = paths[i : i + 6]
            results.update(zip(batch, pool.map(one, batch), strict=True))
    guard()
    raw = encode(results)
    digest = t.put(folder, "owners-" + pin(raw) + ".json", raw)
    report = dict(
        key=key,
        receipt=digest,
        attempt=label,
        paired=PINS,
        planned=len(paths),
        completed=len(results),
        submitted=sum(len(tasks[k]) for k in results),
        matched=sum(len(v["ok"]) for v in results.values()),
        files=Counter(v.get("failure", "completed") for v in results.values()),
        finished=len(results) == len(paths),
        setup_s=round(ready - start, 3),
        dependency_rights_pending=True,
        admitted=0,
        uses=[],
        training=False,
        release=False,
    )
    if report["finished"]:
        t.put(folder, "finished.json", encode(report))
    return report


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit() and len(os.sched_getaffinity(0)) == 7)
    dest = OUT / ("h9_compiled" + label + ".json")
    require(not dest.exists())
    with reserve("eo_h9compiled", 475, 7):
        result = run(label)
        guard()
        immutable(dest, (json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
