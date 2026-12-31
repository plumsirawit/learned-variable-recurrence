"""H9 geometry compiled metadata verification. Bounded CPU-only service."""

import json
import os
import re
from pathlib import Path
import sys

from .native87 import PRIVATE, guard, sha, spec
from .h9_replay import PINS
from .cpu_budget import reserve
from .shards import require

ENGINE = {
    "h9_owner.py": "b8eb91ff05e49e4c6f7761b3e739e2f836a83b2e0edb19c2a3c7840106136cd1",
    "h9_outcomes.py": "4b992f5ab8afc5340e6ac4e05f0384d0a5156d6091cb0258f548ebc97373b56a",
    "owner91.py": "26b753b3b4e21b22966f47dd36279c68470a97bb86130da3c18f18047631d7bb",
    "cache_grants.py": "d087714e19ab128ba102fea7104c613e0f1ed55e2dff2fe6f51adf1211ec146d",
    "project_receipts.py": "32604079f87db617c9bd7379d6e61385cf9b4b302629220f864489501b045cbd",
    "project_owner.py": "5312f83be0c9ab77da9fa23141c97a664fa3caa23f93bec85334419ad84b92dd",
    "project_replay.py": "5f3e91a044ba03b9acd47e0c147bec7e4cb86914f5d1ca25e17aee706ddd9d95",
    "outcomes88.py": "e164c18cb4b76ac65eb60acfeb341d5c9d3be0dde81f15ddf1e141dc880c5653",
    "Owner436.lean": "eb73ad982c98965a1a0e0fa0601ea9287523287edf5c7d15d5eba8edd56beb48",
    "released_replay.py": "7a3ac3e07cfe3063c71b6f27e34e9fc67c0143eca891232826282894b737386e",
    "economics_build.py": "1a80c1c593e9f9ba446cddb1b0409de5e886b92ac161ae5d05121d55bb5514d9",
}


def run(lane):
    guard()
    require(lane == "g" and len(os.sched_getaffinity(0)) <= 7)
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "")
    code = PRIVATE.parent / "lvr-track-e/track_e"
    require(all(sha(code / file) == digest for file, digest in (PINS | ENGINE).items()))
    project = spec(lane)["project"]
    require(not (PRIVATE / "summaryH9owner-g.json").exists())
    with reserve("eo_h9owner" + lane, 475, 7):
        from track_e import h9_owner as worker

        require(Path(worker.__file__).resolve() == code / "h9_owner.py")
        report = worker.run(PRIVATE, guard, project, seconds=386)
        guard()
        if report is not None:
            require(
                report["project"] == project
                and not report["uses"]
                and not report["admitted"]
            )
            require(not report["training_authorization"] and not report["release"])
            worker.t.put(
                PRIVATE, "summaryH9owner-" + lane + ".json", worker.encode(report)
            )


def observe(lane):
    guard()
    project = spec(lane)["project"]
    cursor = PRIVATE / f"cursorH9owner-{project}.json"
    if not cursor.exists():
        return dict(phase="no cursor")
    data = json.loads(cursor.read_bytes())
    require(re.fullmatch("[0-9a-f]{64}", data["key"]) and not data["uses"])
    folder = PRIVATE / ("owners-" + data["key"])
    require(folder.resolve() == folder)
    count = sum(
        bool(re.fullmatch("[0-9a-f]{64}", f.stem)) for f in folder.glob("*.json")
    )
    result = dict(phase="per-file receipts", completed=count, tasks=data["tasks"])
    summary = PRIVATE / ("summaryH9owner-" + lane + ".json")
    if summary.exists():
        doc = json.loads(summary.read_bytes())
        require(doc["key"] == data["key"] and doc["project"] == project)
        require(
            doc["submitted"] == data["submitted"]
            and not doc["uses"]
            and not doc["admitted"]
        )
        digest = doc["receipt"]
        require(re.fullmatch("[0-9a-f]{64}", digest))
        require(sha(folder / ("owners-" + digest + ".json")) == digest)
        require(sha(folder / ("report-" + digest + ".json")) == sha(summary))
        result.update(
            phase="summary",
            digest=sha(summary),
            matched=doc["matched"],
            submitted=doc["submitted"],
            files=doc["files"],
        )
    return result


if __name__ == "__main__":
    run(sys.argv[1])
