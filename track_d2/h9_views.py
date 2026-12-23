"""Reverify H9 dependency and role receipts before independent trial packing."""

import json, sys, os
from pathlib import Path
from .e_fast import shadow
from .native87 import guard, PRIVATE, sha
from .cpu_budget import reserve
from .shards import require
from .e_opt import OUT, STAGES, measure
from .custody_return import immutable
from .f2_data import formal

CONSUMER = "4a75cf526586b37fef3c6acb7e00db49a915cdae949a5ff636174fcb820cdf4e"
ANCESTRY = "6701f3d29f75cd8fc54332284ac2d090638e4a14fb0510253583a4463d05e313"


def run(label):
    from track_e import h9_views as worker

    guard()
    require(sha(Path(worker.__file__)) == CONSUMER)
    path = OUT / "fast_closure.json"
    require(sha(path) == ANCESTRY)
    expected = json.loads(path.read_bytes())
    with measure("revalidate"):
        fresh = shadow()
        require(dict(fresh, stages=expected["stages"]) == expected)
    with measure("views"):
        result = worker.prepare(PRIVATE, guard, formal, fresh, label)
    with measure("readback"):
        dest = PRIVATE / ("h9-views-" + label)
        for name, digest in result["files"].items():
            data = worker.t.read(dest, name + ".jsonl")
            require(
                worker.pin(data) == digest
                and len(data.splitlines()) == result["counts"]["ready_for_dedup"]
            )
        require(worker.pin(worker.t.read(dest, "manifest.json")) == result["manifest"])
    guard()
    return dict(
        result,
        ancestry=ANCESTRY,
        consumer=CONSUMER,
        implementation=sha(Path(__file__)),
        stages=STAGES,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(
        label.isdigit()
        and len(os.sched_getaffinity(0)) == 1
        and os.environ["CUDA_VISIBLE_DEVICES"] == ""
    )
    with reserve("eo_h9views" + label, 385, 1):
        with measure("total"):
            result = run(label)
        guard()
        immutable(
            OUT / ("h9_views" + label + ".json"),
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
