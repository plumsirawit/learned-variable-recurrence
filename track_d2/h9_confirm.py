"""Re-render role evidence, compare bytes, then reproduce a quarantined H9 snapshot."""

import json
import os
from pathlib import Path

from . import h9_views as views, h9_trial_pack as pack
from .native87 import PRIVATE, guard, sha
from .cpu_budget import reserve
from .e_opt import OUT, STAGES, measure
from .custody_return import immutable
from .shards import require
from track_e import transport as t

REFERENCE = "e91624af9f36af99c008aa07248f4f55e23a663272f7c29704ba0952b58b89f9"


def load(file, digest, implementation):
    raw = (OUT / file).read_bytes()
    require(t.sha(raw) == digest)
    doc = json.loads(raw)
    require(doc["implementation"] == sha(Path(implementation)))
    doc.pop("stages")
    return doc


def compare():
    guard()
    first = load("h9_views1.json", pack.RECEIPT, views.__file__)
    expected = load("h9_shadow1.json", REFERENCE, pack.__file__)
    require(
        not any((PRIVATE / name).exists() for name in ("h9-views-2", "h9-shadow-2"))
    )
    with measure("total"):
        second = views.run("2")
        require(dict(second, stages=None) == dict(first, stages=None))
        for key, h in dict(first["files"], manifest=first["manifest"]).items():
            file = "manifest.json" if key == "manifest" else key + ".jsonl"
            a, b = (t.read(PRIVATE / ("h9-views-" + n), file) for n in "12")
            require(a == b and t.sha(a) == h)
    render = dict(STAGES)
    STAGES.clear()
    print("role bytes matched", flush=True)
    # The packer takes the pinned first path, checked byte-for-byte above.
    with measure("total"):
        result = pack.build("2")
        require(dict(result, stages=None) == dict(expected, stages=None))
        digest = result["shadow"]
        for n in "12":
            require(
                sha(pack.s.private(PRIVATE / ("h9-shadow-" + n) / digest)) == digest
            )
    guard()
    return dict(
        manifest=first["manifest"],
        shadow=digest,
        reference=REFERENCE,
        views=render,
        pack=dict(STAGES),
        implementation=sha(Path(__file__)),
        admitted=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    require(
        len(os.sched_getaffinity(0)) == 1
        and os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    )
    with reserve("eo_h9confirm1", 385, 1):
        doc = compare()
        guard()
        immutable(
            OUT / "h9_confirm.json",
            (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode(),
        )
