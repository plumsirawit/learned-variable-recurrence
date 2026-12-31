"""Restartable full-prefix checks for the second H9 geometry build. No admission."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import time

from . import h9_requests as req
from .native87 import PRIVATE, guard, sha
from .cpu_budget import reserve
from .shards import require
from .custody_return import immutable
from .e_opt import OUT
from track_e import h9_replay as r, transport as t
from track_e.digest_offer import pin, encode

PLAN = "7fe6a884ceea20dfaf2c8694a166a5583aad8661337569986692ea0b09dc7f7e"


def inputs():
    raw = (OUT / "h9_requests.json").read_bytes()
    require(pin(raw) == PLAN)
    doc = json.loads(raw)
    require(
        doc["build"] == req.BUILD and doc["implementation"] == sha(Path(req.__file__))
    )
    raw = t.read(PRIVATE, "h9-requests-" + doc["requests"] + ".json")
    require(pin(raw) == doc["requests"])
    record = json.loads(raw)
    require(
        record["implementation"] == doc["implementation"]
        and record["build"] == req.BUILD
    )
    require(record["grants"] == r.PAIRS and not record["uses"])
    project, root, origin, built, counts = req.library()
    plans = record["requests"]
    require(
        plans.keys() == built.keys() & counts.keys() and len(plans) == doc["modules"]
    )
    require(sum(len(x["targets"]) for x in plans.values()) == doc["requested"])
    require(
        all(
            v["source"] == built[k]["source"] and v["submitted"] == counts[k]
            for k, v in plans.items()
        )
    )
    return project, root, origin, plans


def request(raw, plan):
    require(pin(raw) == plan["source"])
    wanted = {end: tuple(target) for end, target in plan["targets"]}
    require(len(wanted) == len(plan["targets"]) <= plan["submitted"])
    if not wanted:
        return b"", wanted
    require(all(0 < k <= len(raw) and k == v[0][-1] for k, v in wanted.items()))
    header = "\n".join(f"{stop} {v[1]}" for stop, v in sorted(wanted.items()))
    return header.encode() + b"\0" + raw[: max(wanted)], wanted


def validate(stdout, wanted, n):
    require(stdout.endswith(b"COMPLETE\n"))
    ok = r.rr.compare(stdout, dict(wanted))
    require(len(ok) == len(set(ok)) and set(ok) <= {v[-1] for v in wanted.values()})
    return dict(status="ok" if len(ok) == n else "partial", ok=ok, output=pin(stdout))


def verify_record(folder, result, binding, wanted, n):
    require(result["binding"] == binding)
    status = result["status"]
    if status in ("ok", "partial"):
        raw = t.read(folder, "output-" + result["output"])
        require(result == dict(binding=binding, **validate(raw, wanted, n)))
    else:
        require(status in ("timeout", "compiler", "header") and result["ok"] == [])
        require((status == "header") == (not wanted))
        if status == "compiler":
            require(
                pin(t.read(folder, "failure-" + result["diagnostic"]))
                == result["diagnostic"]
            )
    return result


def run(order, label):
    start = time.monotonic()
    project, root, origin, plans = inputs()
    engine = pin(encode([PLAN, sha(Path(__file__)), r.original.HARNESS_DIGEST]))
    token = pin(encode([engine, order]))
    dest = t.directory(PRIVATE, "h9-prefix-" + token)
    require(not (dest / "finished.json").exists())
    cursor = dict(key=token, tasks=len(plans), engine=engine, order=order, uses=[])
    t.put(PRIVATE, "h9-prefix-cursor-" + order + ".json", encode(cursor))

    def one(path):
        guard()
        item = plans[path]
        data = t.read(origin, item["source"])
        payload, wanted = request(data, item)
        name = pin(encode(path)) + ".json"
        binding = pin(encode([engine, order, path, item, pin(payload)]))
        if (dest / name).exists():
            return verify_record(
                dest, json.loads(t.read(dest, name)), binding, wanted, item["submitted"]
            )
        doc = dict(status="header", ok=[])
        if wanted:
            args = r.original.command(PRIVATE, root / "library", project, path)
            reply = r.rr.call(args, payload)
            guard()
            if reply is None:
                doc = dict(status="timeout", ok=[])
            elif (
                reply.returncode
                or reply.stderr
                or not reply.stdout.endswith(b"COMPLETE\n")
            ):
                raw = encode([reply.returncode, pin(reply.stderr), pin(reply.stdout)])
                doc = dict(
                    status="compiler",
                    ok=[],
                    diagnostic=t.put(dest, "failure-" + pin(raw), raw),
                )
            else:
                doc = validate(reply.stdout, wanted, item["submitted"])
                require(
                    t.put(dest, "output-" + doc["output"], reply.stdout)
                    == doc["output"]
                )
        doc["binding"] = binding
        t.put(dest, name, encode(doc))
        return verify_record(
            dest, json.loads(t.read(dest, name)), binding, wanted, item["submitted"]
        )

    paths = sorted(plans, reverse=order == "b")
    results = {}
    ready = time.monotonic()
    require(ready < start + 260)
    before = sum(len(p.stem) == 64 for p in dest.glob("*.json"))
    print("ready", order, len(paths), before, flush=True)
    with ThreadPoolExecutor(6) as pool:
        for i in range(0, len(paths), 6):
            guard()
            if time.monotonic() >= start + 386:
                break
            batch = paths[i : i + 6]
            results.update(zip(batch, pool.map(one, batch), strict=True))
            require(
                sum(v["status"] in ("compiler", "timeout") for v in results.values())
                < 6
            )
    guard()
    require(len(results) > before)
    ids = [k for v in results.values() for k in v["ok"]]
    require(len(ids) == len(set(ids)))
    outcome = encode(
        {
            p: {k: v for k, v in rec.items() if k != "binding"}
            for p, rec in results.items()
        }
    )
    digest = t.put(dest, "outcome-" + pin(outcome) + ".json", outcome)
    summary = dict(
        plan=PLAN,
        engine=engine,
        order=order,
        files=dict(Counter(v["status"] for v in results.values())),
        modules=len(paths),
        completed=len(results),
        submitted=sum(plans[p]["submitted"] for p in results),
        matched=len(ids),
        finished=len(results) == len(paths),
        outcomes=digest,
        uses=[],
        admitted=0,
        training=False,
        release=False,
    )
    if summary["finished"]:
        t.put(dest, "finished.json", encode(summary))
    return dict(
        summary,
        prior=before,
        setup_s=round(ready - start, 3),
        slice_s=round(time.monotonic() - ready, 3),
        attempt=label,
    )


if __name__ == "__main__":
    order, label = sys.argv[1:]
    require(
        order in ("a", "b") and label.isdigit() and len(os.sched_getaffinity(0)) == 7
    )
    path = OUT / ("h9_prefix_" + order + label + ".json")
    require(not path.exists())
    with reserve("eo_h9prefix" + order, 475, 7):
        result = run(order, label)
        guard()
        immutable(path, (json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
