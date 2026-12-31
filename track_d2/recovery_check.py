"""Reconcile the full-pack rank history against the proof-only projection and old layout."""

from pathlib import Path
import json
import numpy as np

from . import data_recovery as replay
from .corpus import sha
from .night import OUT, active
from .release import stamp
from .release_audit import write
from .response_balance import compare


def check():
    active()
    spec, steps, controls = replay.plan()
    root = OUT / "data_recovery"
    pack = replay.STORE
    projected = OUT / "views_a/proof/packed"
    result = json.loads((root / "receipt.json").read_bytes())
    history = json.loads((root / "rank_history.json").read_bytes())
    if (
        spec != json.loads((root / "spec.json").read_bytes())
        or result["spec"] != stamp(spec)
        or result["history"] != stamp(history)
        or result["pack"] != spec["pack"]
        or result["weights"]
        or result["uses"]
        or result["release_approved"]
        or result["cuts"] != replay.CUTS
        or result["cursor"] != replay.cursor(spec, 110)
    ):
        raise ValueError("binding")
    replay.compare(spec, history)
    for i in [0, *replay.CUTS]:
        p = root / f"cursor-{i}.json"
        if (i and sha(p) != result["receipts"][str(i)]) or json.loads(
            p.read_bytes()
        ) != replay.receipt(spec, i, [r[:i] for r in history]):
            raise ValueError("chain")

    # Both stores have identical answers. Only the first index field may differ.
    def index(p):
        return [s.split() for s in (p / "sft.idx").read_text().splitlines()]

    a, b = index(pack), index(projected)
    if (
        sha(pack / "sft.bin") != sha(projected / "sft.bin")
        or len(a) != 9087
        or any(x[1:] != y[1:] for x, y in zip(a, b, strict=True))
    ):
        raise ValueError("payload")
    schedule = json.loads((pack / "schedule.json").read_bytes())
    packed = np.memmap(pack / "sft.bin", mode="r", dtype="<u2")

    def cost(s, independent):
        return compare(s, schedule, controls, packed, independent, expected_labels=sum(spec["sft"]))

    original = cost([[b] for b in schedule], False)
    revised = cost(steps, True)
    if (
        revised["order"] != spec["order"]
        or revised["padded_positions"] != result["sft_positions"]
        or sum(max(row["positions"] for row in step) * 3 for step in list(zip(*history))[15:])
        != revised["synchronous_positions_proxy"]
    ):
        raise ValueError("work")
    report = dict(
        **result,
        code=sha(Path(__file__)),
        row_id_changes=sum(x[0] != y[0] for x, y in zip(a, b, strict=True)),
        same_payload=sha(pack / "sft.bin"),
        original=original,
        per_rank=revised,
    )
    write(OUT / "data_check.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    check()
