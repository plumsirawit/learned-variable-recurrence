"""Bounded CPU-only library reconstruction for screening33. No proof or training grants."""

import json
import os
import sys
import time
from pathlib import Path

from . import frozen
from .corpus import sha
from .cpu_budget import reserve
from .guard import ROOT
from .shards import require

PLANS = {
    "g": ("DifferentialGeometry", "488a42e02b481dd5d4055b6f1be7f83b97e4c6298a232cec3dc7e6c4e95dc08a",
          "e42ede2cfb8470928a9928c3a45b8a737bc3bafc7111b665b5af7719d9866a4f"),
    "n": ("Nyll", "a68eaa41babbd3cffd4246df3471b3439aacb465447d1488c2595b12b7d7dcac",
          "6c1cf53bbfdf9e8b67184bbf9c1eb4950bf357a0c7445267e0d4139f0f5fc23e"),
}
PRIVATE = ROOT.parent / "lvr-e-private"


def guard():
    frozen.guard()
    frozen.private(PRIVATE)
    require(not any((PRIVATE / x).exists() for x in ("STOP", "REVOKED")))


def spec(lane):
    guard()
    project, token, digest = PLANS[lane]
    plan = PRIVATE / ("plan87-" + token + ".json")
    require(sha(plan) == digest)
    doc = json.loads(plan.read_bytes())
    require(doc["project"] == project and doc["token"] == token and not doc["uses"])
    return doc


def run(lane):
    from track_e import build87 as b
    os.umask(0o077)
    doc = spec(lane)
    project = doc["project"]
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "" and len(os.sched_getaffinity(0)) <= 8)
    require(sha(PRIVATE / "runtime87.json") ==
            "7c570875ee5e509cc941b09a6a3a0ce6c500f9c83a029a8819c105f49a0cd78a")
    require(Path(b.__file__).resolve() == ROOT.parent / "lvr-track-e/track_e/build87.py")
    with reserve("native87" + lane, 475, 8):
        started = time.monotonic()
        # Verify the plan before any compiler call, including on manual continuation.
        *_, actual = b.plan(PRIVATE, guard, project)
        require(actual == doc["token"])
        left = int(386 - (time.monotonic() - started))
        require(left >= 120)
        root, verified, result = b.build(PRIVATE, guard, project, seconds=left)
        guard()
        require(result["token"] == actual and result["planned"] == doc["planned"])
        counts = b.targets(PRIVATE, project, json.loads(b.t.read(
            PRIVATE / ("recovery87-" + b.rec.b.src.PROJECTS[project][1]), "index.json")))
        covered = sum(v for path, v in counts.items() if path in verified)
        receipt = dict(plan=PLANS[lane][2], report=b.pin(b.encode(result)), covered=covered,
                       selected=doc["selected"], uses=[], admitted=0, finished=result["finished"])
        b.t.put(root, "coverage-" + receipt["report"] + ".json", b.encode(receipt))
        print(receipt, flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
