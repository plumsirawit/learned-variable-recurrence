"""Extend the cold and same-parent comparison using exact prior receipt matches."""

import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

from . import boundary, cached, cached_build
from .amended import R, load
from .corpus import sha
from .f2_scan import F, read
from .frontier import inputs, MANIFEST, digest
from .night import OUT, active
from .projection import traces, actions
from .release import stamp, portable_pack
from .release_audit import write
from .replay import runtime
from .verify_v5 import MANIFEST as CURRENT


def prior(link):
    old = load(R / "night/cache.json")
    if old["chain"] != link or old["actions"] != {"both_matched": 5293}:
        raise ValueError("missing pairs")
    history = {}
    for name, h in old["pins"].items():
        d = OUT / name
        worker = boundary if name.startswith("bound") else cached
        rec = load(d / "receipt.json")
        if (
            sha(d / "receipt.json") != h
            or rec["code"] != sha(Path(worker.__file__))
            or rec["probe"] != worker.BUILD
            or rec["rows"] != sha(d / "rows.jsonl")
        ):
            raise ValueError("prior")
        if worker == cached:
            with (d / "rows.jsonl").open() as f:
                for r in map(json.loads, f):
                    if r["status"] != "matched" or r["parent"] in history:
                        raise ValueError("prior result")
                    history[r["parent"]] = r["events"]
    if len(history) != 1665:
        raise ValueError("scope")
    return history


def roster():
    active()
    runtime()
    source = OUT / "v5b"
    meta = load(source / "manifest.json")
    g = load(source / "lineage.json")
    s = g["lineage"][g["direct"]]["parents"][0]
    if (
        sha(source / "manifest.json") != CURRENT
        or meta["rights"] != sha(source / "lineage.json")
        or meta["records"] != sha(source / "direct.jsonl")
        or g["lineage"][s]["sha256"] != sha(source / "direct-parents.json")
        or digest(cached_build.source()) != cached.SRC
    ):
        raise ValueError("pack")
    portable_pack(g["lineage"], g["packs"]["sft.bin"])
    parents = load(source / "direct-parents.json")
    link, chains = traces()
    old = prior(link)
    selected = {}
    all_actions = []
    with (source / "direct.jsonl").open() as f:
        for k, u, x, y in map(json.loads, f):
            if k == "whole" and u in chains and len(chains[u]["steps"]) > 1:
                all_actions.extend(actions(x, y, chains[u]))
                selected[u] = x + y
    if (
        len(selected) != 3398
        or len(all_actions) != 11258
        or stamp(all_actions) != g["lineage"][g["action_accounting"]]["sha256"]
    ):
        raise ValueError("membership")
    needed = {parents[u]["path"] for u in selected}
    pins = inputs(MANIFEST)
    tasks = {}
    reused = {}
    for i, (path, oid, _) in enumerate(pins):
        if path not in needed:
            continue
        active()
        d = read(F / "input" / f"{i:04}.json", pins)
        raw = d["raw"].encode()
        for r in d["decls"]:
            u = r["id"]
            if u not in selected:
                continue
            off = chains[u]["offset"]
            text = selected[u].encode()
            if (
                parents[u]["path"] != path
                or parents[u]["oid"] != oid
                or d["group"] != "sft"
                or u in tasks
                or u in reused
                or raw[off : off + len(text)] != text
            ):
                raise ValueError("identity")
            steps = chains[u]["steps"]
            ends = [off + q["start"] for q in steps]
            expected = [
                [digest(raw[:e].decode()), len(q["incoming"]), digest(q["before"])]
                for e, q in zip(ends, steps, strict=True)
            ]
            if u in old:
                if old[u] != expected:
                    raise ValueError("prior observation")
                reused[u] = expected
            else:
                tasks[u] = (u, r["name"], raw, ends, expected)
    if tasks.keys() | reused.keys() != selected.keys():
        raise ValueError("incomplete")
    order = sorted(tasks, key=lambda u: stamp(["action5", u]))
    spec = dict(
        manifest=CURRENT,
        code=sha(Path(__file__)),
        chain=link,
        old=sha(R / "night/cache.json"),
        cold=boundary.BUILD,
        cached=cached.BUILD,
        reused=stamp(reused),
        prior_parents=len(reused),
        prior_events=sum(map(len, reused.values())),
        order=stamp(order),
        new_parents=len(order),
        new_events=sum(len(tasks[u][3]) for u in tasks),
        expected=stamp([tasks[u][-1] for u in order]),
        training_authorization=False,
        uses=[],
        release_approved=False,
    )
    return spec, [tasks[u] for u in order]


def cold(t):
    u, name, raw, ends, ref = t
    obs = []
    for i, (pos, (_, n, h)) in enumerate(zip(ends, ref, strict=True)):
        r = boundary.audit((u, i, name, raw, pos, n, h))
        obs.append([r["prefix"], n, r["observed"]])
    return dict(parent=u, status="matched" if obs == ref else "different", events=obs)


async def hot(limit, t):
    u, name, raw, ends, ref = t
    async with limit:
        status, obs = await cached.run(name, raw, ends)
    if status == "complete":
        status = "matched" if obs == ref else "different"
    return dict(parent=u, status=status, events=obs)


async def main(mode):
    if mode not in {"action5cold", "action5hot", "report"}:
        raise ValueError("scope")
    pin, tasks = roster()
    if mode == "report":
        links = {}
        for name in ["action5cold", "action5hot"]:
            p = OUT / name
            r = load(p / "receipt.json")
            if (
                any(r[k] != v for k, v in pin.items())
                or r["rows"] != sha(p / "rows.jsonl")
                or r["counts"] != {"matched": len(tasks)}
                or r["mode"] != name
            ):
                raise ValueError("receipt")
            with (p / "rows.jsonl").open() as f:
                for t, row in zip(tasks, map(json.loads, f), strict=True):
                    if row != dict(parent=t[0], status="matched", events=t[-1]):
                        raise ValueError("result")
            links[name] = sha(p / "receipt.json")
        result = dict(
            **pin,
            receipts=links,
            parents=len(tasks) + pin["prior_parents"],
            events=pin["new_events"] + pin["prior_events"],
        )
        write(OUT / "actions5.json", result)
        print(json.dumps(result, indent=2))
        return
    folder = OUT / mode
    folder.mkdir(mode=0o700)
    counters = Counter()

    def record(file, r):
        counters[r["status"]] += 1
        print(json.dumps(r), file=file, flush=True)
        if counters.total() % 100 == 0:
            print(counters, flush=True)

    rows = folder / "rows.jsonl"
    with rows.open("x") as f:
        if mode == "action5cold":
            tests = boundary.controls()
            with ThreadPoolExecutor(12) as pool:
                for r in pool.map(cold, tasks):
                    record(f, r)
        else:
            tests = await cached.controls()
            limit = asyncio.Semaphore(12)
            jobs = [asyncio.create_task(hot(limit, t)) for t in tasks]
            for j in jobs:
                record(f, await j)
    result = dict(**pin, mode=mode, tests=tests, counts=counters, rows=sha(rows))
    write(folder / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
