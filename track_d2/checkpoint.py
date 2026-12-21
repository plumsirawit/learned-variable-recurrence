"""Reopen published checkpoints on CPU and check the complete lineage."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


import json
from pathlib import Path
import sys
import torch

from .frontier import W, check, A
from .corpus import sha
from .bpe import E
from .rehearse import controls, cursor, length
from .replay import runtime
from .train import compare


def main(folder):
    check()
    deps = runtime()
    (second,) = (W / "bundles").glob("d01-*/meta/STOP")
    for path in (second, A.parent / "meta/STOP"):
        if sha(path) != "0890352778aa2ced110ab62535c1ab7591316535929bb42c75ff123756cc67b6":
            raise ValueError("historical stop drift")
    pins = {
        r["part"]: r["sha"]
        for r in map(json.loads, (E / "restart.jsonl").read_text().splitlines())
        if "sha" in r
    }
    spec = controls()
    batches = json.loads((W / "supervised.json").read_text())
    blocks = batches[:11] + [max(batches, key=length)]
    sizes = {}
    for name, step, parent in [
        ("control", 52, None),
        ("dense", 16, None),
        ("transition", 46, "dense"),
        ("restart", 52, "transition"),
    ]:
        path = folder / (name + ".pt")
        if sha(path) != pins[name] or path.with_suffix(".sha256").read_text().strip() != pins[name]:
            raise ValueError("receipt mismatch")
        state = torch.load(path, map_location="cpu", weights_only=True)
        if (
            state["spec"] != spec
            or state["step"] != step
            or state["cursor"] != cursor(step, blocks)
            or state["parent"] != pins.get(parent)
        ):
            raise ValueError("bad checkpoint provenance")
        sizes[name] = path.stat().st_size
        tensors = list(state["model"].values()) + [
            t for s in state["optimizer"]["state"].values() for t in s.values()
        ]
        if any(not torch.isfinite(t).all() for t in tensors):
            raise ValueError("nonfinite state")
        del tensors, state
    compare(folder / "control.pt", folder / "restart.pt")
    print(json.dumps(dict(dependencies=deps, stops=2, finite=True, matched=True, bytes=sizes)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
