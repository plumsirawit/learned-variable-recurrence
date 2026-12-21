"""Independent CPU inspection of the historical F2 smoke receipts."""

import json
from pathlib import Path
import sys
import torch

from .f2_scan import REPORT
from .rehearse import controls, length, cursor, STORE
from .corpus import sha
from .train import compare


def inspect(folder):
    spec = controls()
    rows = list(map(json.loads, (REPORT / "gpu.jsonl").read_text().splitlines()))
    if rows[-1]["spec"] != spec or not rows[-1]["recovered"]:
        raise ValueError("wrong source or lineage")
    pins = {r["part"]: r["sha"] for r in rows if "sha" in r}
    schedule = json.loads((STORE / "schedule.json").read_text())
    longest = max(schedule, key=length)
    blocks = [b for b in schedule if b != longest][:11] + [longest]
    for part, parent, step in [
        ("control", None, 52),
        ("dense", None, 16),
        ("transition", "dense", 46),
        ("restart", "transition", 52),
    ]:
        path = folder / (part + ".pt")
        if sha(path) != pins[part] or path.with_suffix(".sha256").read_text().strip() != pins[part]:
            raise ValueError("receipt mismatch")
        state = torch.load(path, map_location="cpu", weights_only=True)
        if (
            state["spec"] != spec
            or state["parent"] != pins.get(parent)
            or state["step"] != step
            or state["cursor"] != cursor(step, blocks)
        ):
            raise ValueError("drift")
        tensors = list(state["model"].values()) + [
            x for obj in state["optimizer"]["state"].values() for x in obj.values()
        ]
        if any(not torch.isfinite(x).all() for x in tensors):
            raise ValueError("nonfinite state")
        del tensors, state
    compare(folder / "control.pt", folder / "restart.pt")
    print(json.dumps(dict(images=4, all_finite=True, equal=True, per_trajectory=cursor(52, blocks))))


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
