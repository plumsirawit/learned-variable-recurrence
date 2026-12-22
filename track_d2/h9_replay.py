"""Guarded, bounded offline H9 geometry checks. No scoring or training entry point."""

import json
import os
from pathlib import Path
import sys

from .native87 import PRIVATE, guard, sha, spec
from .cpu_budget import reserve
from .shards import require

PINS = {
    "h9_grants.py": "7510c6aa5a46e9845e823f8de103590071ece9442cb900033d726c25eae5016a",
    "h9_link.py": "f174ccd1a044ee3c3ad847aeba6fae691493273dcbf5e3f1a64a249e53e50c81",
    "h9_replay.py": "f2204dcb879962e87317cc3636b973210960c3b980a693441c4a10efe6c2b0fc",
    "link88.py": "32e67fd39e9c4f821cecce1b631abe243a884a7a6f75212909fd216c90b42674",
    "replay88.py": "a385695f7fce947608003083000649d060d0572882bbe8504078e8c4af92aa60",
    "rights88.py": "a9ab9238c5718a938d2ef1c300e70638504ece4219edcc58e42578888668559c",
}
LANES = ("ga", "gb")


def run(key):
    guard()
    require(key in LANES and len(os.sched_getaffinity(0)) <= 7)
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "")
    code = PRIVATE.parent / "lvr-track-e/track_e"
    require(all(sha(code / file) == digest for file, digest in PINS.items()))
    from track_e import h9_replay as r

    require(Path(r.__file__).resolve() == code / "h9_replay.py")
    project = spec(key[0])["project"]
    require(not (PRIVATE / ("summaryH9-" + key + ".json")).exists())
    with reserve("eo_h9replay" + key, 475, 7):
        report = r.run(PRIVATE, guard, project, key[1], seconds=386)
        guard()
        if report is not None:
            require(report["project"] == project and report["lane"] == key[1])
            require(not report["uses"] and report["admitted"] == 0)
            r.t.put(PRIVATE, "summaryH9-" + key + ".json", r.encode(report))


def observe(key):
    guard()
    require(key in LANES)
    project = spec(key[0])["project"]
    cursor = PRIVATE / f"cursorH9-{project}-{key[1]}.json"
    if not cursor.exists():
        return dict(phase="no cursor")
    data = json.loads(cursor.read_bytes())
    folder = PRIVATE / data["directory"]
    require(
        folder.resolve() == folder
        and folder.parent == PRIVATE
        and folder.name.startswith("project-checks-")
    )
    count = sum(len(f.stem) == 64 for f in folder.glob("*.json"))
    result = dict(phase="per-file receipts", completed=count, tasks=data["tasks"])
    summary = PRIVATE / ("summaryH9-" + key + ".json")
    if summary.exists():
        doc = json.loads(summary.read_bytes())
        require(doc["engine"] == data["engine"] and doc["grants"] == data["grants"])
        require(doc["project"] == project and doc["lane"] == key[1])
        require(not doc["uses"] and doc["admitted"] == 0)
        require(sha(folder / ("outcome-" + doc["receipt"] + ".json")) == doc["receipt"])
        require(sha(folder / ("summary-" + doc["receipt"] + ".json")) == sha(summary))
        result.update(
            phase="summary",
            digest=sha(summary),
            passed=doc["passed"],
            submitted=doc["submitted"],
            files=doc["files"],
        )
    return result


if __name__ == "__main__":
    run(sys.argv[1])
