"""Frozen joint validation, both orders per arm and round. No live grant."""

from pathlib import Path
import json
import sys
import os
from . import fast_joint_dev as dev
from .e_opt import OUT, STAGES, measure
from .cpu_budget import reserve
from .native87 import guard, PRIVATE, sha
from .shards import require
from .custody_return import immutable
from track_e import fast_rows, transport as t
from track_e.digest_offer import pin, encode


def run():
    with measure("bind"):
        rows = fast_rows.cohort(PRIVATE, guard, "validation")
        require(sum(r["attempts"] for r in rows) == 21)
        expected = pin(
            encode(sorted(item[-1] for row in rows for item in row["wanted"]))
        )
    with measure("setup"):
        roots, indices, bins = dev.verified()
        for row in rows:
            require(indices[row["project"]][row["path"]]["source"] == row["source"])
    with measure("controls"):
        lib = roots["DifferentialGeometry"][0]
        checks = dev.ft.controls(None, lib)
        require(checks == dev.ft.controls(bins["DifferentialGeometry"], lib))
    with measure("owners"):
        owners = {}
        result = dev.owners(rows, roots, indices, capture=owners)
        require(result["matches"] == 21 and len(owners) == 4)
        folder = t.directory(PRIVATE, "joint-validation")
        records = t.put(folder, "owners.json", encode(owners))
        require(records == pin(t.read(folder, "owners.json")))
    rounds = []
    for i, order in enumerate(([False, True], [True, False])):
        pair = []
        for native in order:
            passes = []
            for rev in (bool(i), not i):
                arm = dev.ft.arm(rows[::-1] if rev else rows, roots, bins, native)
                arm["reverse"] = rev
                print(i, native, rev, arm["errors"], arm["matches"], flush=True)
                passes.append(arm)
            pair.append(passes)
        rounds.append(pair)
    with measure("readback"):
        require(dev.verified() == (roots, indices, bins))
    all_arms = [a for pair in rounds for role in pair for a in role]
    # Unsupported headers stay unresolved, including when they agree.
    equivalent = all(
        not a["errors"]
        and a["matches"] == a["requests"]
        and a["identities"] == expected
        and a["attempts"] == 21
        for a in all_arms
    )
    equivalent &= all(
        len({a["outputs"] for a in all_arms if a["reverse"] == rev}) == 1
        for rev in (True, False)
    )
    return dict(
        equivalent=equivalent,
        rows=pin(encode(rows)),
        plan=fast_rows.f.PLAN,
        join=dev.JOIN,
        trial=dev.TRIAL,
        gap=dev.GAP,
        shared=sha(Path(dev.__file__)),
        implementation=sha(Path(__file__)),
        controls=pin(encode(checks)),
        owners=result,
        owner_receipt=records,
        rounds=rounds,
        stages=STAGES,
        admitted=0,
        uses=[],
        training_authorization=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(
        label.isdigit()
        and len(os.sched_getaffinity(0)) == 1
        and os.environ["CUDA_VISIBLE_DEVICES"] == ""
    )
    with reserve("eo_fastvaljoint" + label, 385, 1):
        with measure("total"):
            doc = run()
        guard()
        immutable(
            OUT / "fast_validate.json",
            (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode(),
        )
        require(doc["equivalent"])
