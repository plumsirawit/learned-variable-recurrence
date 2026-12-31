"""Rebuild the exact post-lexical geometry dependency plan. No role grants."""

from collections import Counter
import json
import os
from pathlib import Path
import sys

from track_e import h9_replay as r, replay88 as replay, transport as t
from track_e.digest_offer import pin, encode

from .h9_replay import PINS
from .native87 import PRIVATE, guard, sha, spec
from .cpu_budget import reserve
from .shards import require
from .e_opt import measure, STAGES, OUT
from .custody_return import immutable

b = r.audit


def inputs():
    guard()
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "")
    code = PRIVATE.parent / "lvr-track-e/track_e"
    require(Path(r.__file__).resolve() == code / "h9_replay.py")
    require(all(sha(code / f) == h for f, h in PINS.items()))
    project = spec("g")["project"]
    require(project == b.GEO)
    return project


def closure(project, counts):
    origin, idx, expected, current, base, _, token = b.plan(PRIVATE, guard, project)
    require(token == spec("g")["token"])
    review = (b.rec.ROOT / "rights88.json").read_bytes()
    require(pin(review) == replay.RIGHTS)
    doc = json.loads(review)
    require(doc["reviewer"] == sha(Path(replay.rights88.__file__)) and not doc["uses"])
    folder = PRIVATE / (
        "geometry-rights88-" + pin(encode([doc["review"], doc["reviewer"]]))
    )
    raw = t.read(folder, "index.json")
    require(pin(raw) == doc["index"])
    rows = json.loads(raw)
    raw = t.read(base, "inventory.json")
    require(pin(raw) == b.PREVIOUS[project][1])
    prior = json.loads(raw)
    _, _, previous, _, _ = b.rec.scope(PRIVATE, guard, project)
    graph = {}
    require(rows.keys() == expected.keys() and counts.keys() <= rows.keys())
    for path, rec in rows.items():
        guard()
        require(rec["source"] == idx[path] and rec["local"] == (path in current))
        if rec["status"] not in {"inherited", "explicit", "supplement"} or rec["uses"]:
            continue
        if path in previous and path not in prior:
            continue
        if rec["header"]:
            require(pin(t.read(folder, rec["header"])) == rec["header"])
        require(
            rec["compiled"] == expected[path][Path(path).with_suffix(".olean").name]
        )
        data = t.read(origin, idx[path], 4 << 20)
        require(pin(data) == idx[path])
        text = data.decode()
        deps = b.compiler.b.dependencies(project, text)
        if deps is not None:
            graph[path] = deps | b.compiler.a.additional_imports(text, project)
    reach = b.needed(graph, counts)
    require(
        all(set(reach[p]) == set(current[p]) for p in reach.keys() & current.keys())
    )
    cache = {}
    for path in reach:
        if path in current:
            cache[path] = "current"
        elif path in prior:
            require(
                prior[path]["source"] == idx[path]
                and prior[path]["files"] == expected[path]
            )
            cache[path] = "extension"
    require(all(set(reach[p]) <= cache.keys() for p in cache))
    return origin, idx, expected, reach, cache, base, token


def plan():
    project = inputs()
    with measure("library"):
        _, built, inventory, _ = r.library(PRIVATE, guard, project)
    counts, ids = Counter(), set()
    with measure("bindings"):
        for i, scope in enumerate(r.link.SCOPES):
            guard()
            rows, pair = r.link.linked(PRIVATE, guard, scope)
            require(pin(encode(pair)) == r.PAIRS[i])
            for q, x, ref, file, _, _, status in rows:
                require(q["example_id"] not in ids and ref["project"] == project)
                ids.add(q["example_id"])
                if status == "lexical_pass" and x["path"] not in built:
                    counts[x["path"]] += 1
            print("scope", i, flush=True)
    require(len(ids) == 3493 and sum(counts.values()) == 1896)
    with measure("closure"):
        origin, idx, expected, reach, cache, base, token = closure(project, counts)
        require(token == inventory["token"])
    size = 0
    with measure("reuse_readback"):
        for path, source in cache.items():
            guard()
            root = base if source == "extension" else PRIVATE / ("verified87-" + token)
            for name, digest in expected[path].items():
                data = t.read(root / "library" / Path(path).parent, name)
                require(pin(data) == digest)
                size += len(data)
    payload = encode(
        dict(
            counts=dict(counts),
            grants=r.PAIRS,
            register=r.link.hg.REGISTER,
            inventory=inventory,
            rights=replay.RIGHTS,
            graph={k: sorted(v) for k, v in reach.items()},
            cache=cache,
            implementation=sha(Path(__file__)),
            prior=b.PREVIOUS[project],
            flags=b.compiler.FLAGS[project],
            admitted=0,
            uses=[],
        )
    )
    guard()
    digest = t.put(PRIVATE, "h9-extension-" + pin(payload) + ".json", payload)
    return dict(
        plan=digest,
        implementation=sha(Path(__file__)),
        pending=sum(counts.values()),
        roots=len(counts),
        planned=len(reach),
        reuse=dict(Counter(cache.values())),
        reuse_bytes=size,
        missing=len(reach) - len(cache),
        blocked=sum(counts[k] for k in counts.keys() - reach.keys()),
        admitted=0,
        uses=[],
        training=False,
        release=False,
        stages=STAGES,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit() and len(os.sched_getaffinity(0)) == 1)
    with reserve("eo_h9extension" + label, 385, 1):
        with measure("total"):
            result = plan()
        guard()
        immutable(
            OUT / "h9_extension.json",
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
