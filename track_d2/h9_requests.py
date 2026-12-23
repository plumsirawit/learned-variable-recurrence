"""Bind build-held geometry claims to exact new local outputs and original proof requests."""

from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

from . import h9_build as build
from .h9_owner import PINS, ENGINE
from .cpu_budget import reserve
from .custody_return import immutable
from .e_opt import E, OUT, STAGES, measure
from .native87 import guard, PRIVATE, sha
from .shards import require
from track_e import h9_replay as r, transport as t
from track_e.digest_offer import pin, encode

BUILD = "27353d6f2e52f45f93fa82aa385ac7bae760d8117483900379df85460d13d45e"


def library():
    guard()
    require(os.environ["CUDA_VISIBLE_DEVICES"] == "")
    require(all(sha(E / "track_e" / f) == h for f, h in (PINS | ENGINE).items()))
    raw = (OUT / "h9_build1.json").read_bytes()
    require(pin(raw) == BUILD)
    summary = json.loads(raw)
    require(summary["finished"] and not summary["failures"] and not summary["uses"])
    require(
        summary["implementation"] == sha(Path(build.__file__))
        and summary["plan"] == build.RECEIPT
    )
    project, origin, idx, expected, reach, counts, cache, _, _, key = build.context()
    require(key == summary["key"])
    root = t.private(PRIVATE / ("h9-build-" + key))
    raw = t.read(root, "inventory.json")
    require(pin(raw) == summary["verified"])
    built = json.loads(raw)
    require(
        built.keys() == reach.keys()
        and len(built) == summary["matched"] == summary["planned"]
    )
    for path, item in built.items():
        guard()
        require(item["source"] == idx[path] and item["files"] == expected[path])
        require(
            item.get("reuse") == cache.get(path) and set(reach[path]) <= built.keys()
        )
        require(t.read(root, pin(encode(path)) + ".json") == encode(item))
    build.verify(t.private(root / "library"), built)
    require(
        sum(counts.values()) == 1896
        and sum(n for p, n in counts.items() if p in built)
        == summary["covered"]
        == 1894
    )
    return project, root, origin, built, counts


def prepare():
    with measure("library"):
        project, root, origin, built, counts = library()
    ids = set()
    tasks = defaultdict(list)
    pending = Counter()
    with measure("bindings"):
        for i, spec in enumerate(r.link.SCOPES):
            guard()
            rows, pair = r.link.linked(PRIVATE, guard, spec)
            require(pin(encode(pair)) == r.PAIRS[i])
            for q, x, review, f, _, _, state in rows:
                uid = q["example_id"]
                require(uid not in ids and review["project"] == project)
                ids.add(uid)
                p = x["path"]
                if state != "lexical_pass" or p not in counts:
                    continue
                pending[p] += 1
                if p in built:
                    require(
                        built[p]["source"] == f["sha256"]
                        and f["license"] == "Apache-2.0"
                        and f["attribution"]
                        and not review["teacher"]
                    )
                    tasks[p].append((q, x))
            print("scope", i, flush=True)
    require(
        pending == counts and len(ids) == 3493 and sum(map(len, tasks.values())) == 1894
    )
    requests = {}
    with measure("targets"):
        for path, rows in sorted(tasks.items()):
            guard()
            h = built[path]["source"]
            data = t.read(origin, h)
            require(pin(data) == h)
            wanted = r.rr.targets(data, rows)
            requests[path] = dict(
                source=h, submitted=len(rows), targets=sorted(wanted.items())
            )
    private = encode(
        dict(
            requests=requests,
            build=BUILD,
            grants=r.PAIRS,
            implementation=sha(Path(__file__)),
            uses=[],
        )
    )
    digest = t.put(PRIVATE, "h9-requests-" + pin(private) + ".json", private)
    return dict(
        requests=digest,
        build=BUILD,
        implementation=sha(Path(__file__)),
        modules=len(tasks),
        submitted=1894,
        requested=sum(len(v["targets"]) for v in requests.values()),
        stages=STAGES,
        uses=[],
        admitted=0,
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit() and len(os.sched_getaffinity(0)) == 1)
    with reserve("eo_h9requests" + label, 385, 1):
        with measure("total"):
            result = prepare()
        guard()
        immutable(
            OUT / "h9_requests.json",
            (json.dumps(result, indent=2, sort_keys=True) + "\n").encode(),
        )
