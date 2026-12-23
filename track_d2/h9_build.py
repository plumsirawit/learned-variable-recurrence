"""Guarded, restartable H9 extension. Existing private sources and isolated compiler only."""

from collections import Counter
import json
import os
from pathlib import Path
import sys
from time import monotonic

from . import h9_extension as plan
from .native87 import PRIVATE, guard, sha
from .cpu_budget import reserve
from .shards import require
from .e_opt import OUT
from .custody_return import immutable
from track_e.digest_offer import pin, encode
from track_e import transport as t

b = plan.b
RECEIPT = "ce2774ccaa34235d9be2c1befe30b098d939ed17c5b6a34b8b6cc852eea23f66"


def context():
    project = plan.inputs()
    raw = (OUT / "h9_extension.json").read_bytes()
    require(pin(raw) == RECEIPT)
    rec = json.loads(raw)
    digest = rec["plan"]
    raw = t.read(PRIVATE, "h9-extension-" + digest + ".json")
    require(pin(raw) == digest)
    data = json.loads(raw)
    require(data["implementation"] == rec["implementation"] == sha(Path(plan.__file__)))
    require(
        data["rights"] == plan.replay.RIGHTS
        and data["register"] == plan.r.link.hg.REGISTER
    )
    require(
        data["grants"] == plan.r.PAIRS and data["flags"] == b.compiler.FLAGS[project]
    )
    require(not data["uses"] and not data["admitted"])
    root, built, inventory, src = plan.r.library(PRIVATE, guard, project)
    require(inventory == data["inventory"])
    counts = data["counts"]
    origin, idx, expected, reach, cache, base, token = plan.closure(project, counts)
    require(origin == src and token == inventory["token"])
    require(reach == data["graph"] and cache == data["cache"])
    require(
        {k for k, v in cache.items() if v == "current"} == reach.keys() & built.keys()
    )
    key = pin(encode([RECEIPT, sha(Path(__file__)), token, digest]))
    return project, origin, idx, expected, reach, counts, cache, root, base, key


def verify(lib, verified):
    paths = set()
    for path, entry in verified.items():
        guard()
        folder = lib / Path(path).parent
        for name, h in entry["files"].items():
            require(pin(t.read(folder, name)) == h)
            paths.add(folder / name)
    tree = set(lib.rglob("*"))
    require(not any(p.is_symlink() for p in tree))
    files = {p for p in tree if not p.is_dir()}
    require(
        paths <= files and all(p.is_file() and p.stat().st_nlink == 2 for p in files)
    )
    links = files - paths
    require(
        len(links) == len(paths) and all(p.name.startswith(".pending-") for p in links)
    )

    def inodes(items):
        return {(p.parent, p.stat().st_dev, p.stat().st_ino) for p in items}

    require(inodes(paths) == inodes(links) and len(inodes(paths)) == len(paths))


def run(label):
    start = monotonic()
    project, origin, idx, expected, reach, counts, cache, root, base, key = context()
    project_root = t.directory(PRIVATE, "h9-build-" + key)
    lib = t.directory(project_root, "library")
    out = t.directory(project_root, "outputs")
    require(not (project_root / "inventory.json").exists())
    guard()
    t.put(
        PRIVATE,
        "h9-build-cursor-" + label + ".json",
        encode(dict(key=key, plan=RECEIPT, planned=len(reach))),
    )
    print("planned", len(reach), len(cache), flush=True)
    # Revalidate the entire existing tree before exposing it to any compiler.
    prior = {}
    for path in reach:
        guard()
        name = pin(encode(path)) + ".json"
        if (project_root / name).exists():
            doc = json.loads(t.read(project_root, name))
            require(doc["source"] == idx[path])
            if "held" not in doc:
                require(doc["files"] == expected[path])
                prior[path] = doc
    require(all(set(reach[p]) <= prior.keys() for p in prior))
    verify(lib, prior)

    def one(path):
        guard()
        if path in prior:
            return prior[path]
        name = pin(encode(path)) + ".json"
        if (project_root / name).exists():
            held = json.loads(t.read(project_root, name))["held"]
            require(held in {"timeout", "compiler", "mismatch"})
            return held
        if path in cache:
            old = root if cache[path] == "current" else base
            source = old / "library" / Path(path).parent
            doc = dict(source=idx[path], files=expected[path], reuse=cache[path])
        else:
            result = b.compiler.compile_one(
                PRIVATE, guard, project, origin, idx, lib, out, path, expected[path]
            )
            if isinstance(result, str):
                require(result in {"timeout", "compiler", "mismatch"})
                t.put(project_root, name, encode(dict(source=idx[path], held=result)))
                return result
            source, doc = result
            require(doc["source"] == idx[path] and doc["files"] == expected[path])
        dest = lib
        for part in Path(path).parent.parts:
            dest = t.directory(dest, part)
        for file, h in expected[path].items():
            raw = t.read(source, file)
            require(pin(raw) == h and t.put(dest, file, raw) == h)
        t.put(project_root, name, encode(doc))
        return doc

    verified, failures = {}, {}
    ready = monotonic()
    require(ready < start + 260)
    finished = b.queue.run_graph(reach, one, guard, start + 386, verified, failures)
    end = monotonic()
    guard()
    require(prior.items() <= verified.items())
    verify(lib, verified)
    if finished:
        require(
            verified.keys() | failures.keys() == reach.keys()
            and cache.keys() <= verified.keys()
        )
        t.put(project_root, "inventory.json", encode(verified))
    held = t.put(project_root, "holds-" + label + ".json", encode(failures))
    guard()
    return dict(
        key=key,
        plan=RECEIPT,
        implementation=sha(Path(__file__)),
        finished=finished,
        planned=len(reach),
        matched=len(verified),
        reused=len(cache.keys() & verified.keys()),
        resumed=len(prior),
        covered=sum(n for k, n in counts.items() if k in verified),
        failures=dict(Counter(failures.values())),
        verified=pin(encode(verified)),
        holds=held,
        setup_s=round(ready - start, 3),
        queue_s=round(end - ready, 3),
        readback_s=round(monotonic() - end, 3),
        uses=[],
        admitted=0,
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit() and len(os.sched_getaffinity(0)) == 7)
    require(not (PRIVATE / ("h9-build-cursor-" + label + ".json")).exists())
    with reserve("eo_h9build", 475, 7):
        result = run(label)
        guard()
        immutable(
            OUT / ("h9_build" + label + ".json"),
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
