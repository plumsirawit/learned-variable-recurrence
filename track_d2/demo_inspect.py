"""Postflight integrity and timing report. CPU inspection only, no model creation."""

import json
import math
import statistics
import torch

from .demo import DEST, ROOT, plan, read_image, compare, DENSE, LAST, GLOBAL, PIN
from .corpus import sha


def inspect():
    g, m, s = plan()
    spec = json.loads((DEST / "spec.json").read_bytes())
    if spec["manifest"] != PIN or spec["seed"] != 29 or spec["rights"] != m["rights"]:
        raise ValueError("wrong input")
    events = [
        json.loads(line)
        for line in (ROOT / "demo29.log").read_text().splitlines()
        if line.startswith("{")
    ]
    if not any(e.get("preflight") == "exact" for e in events):
        raise ValueError("no preflight")
    compare(DEST / "reference.pt", DEST / "restart.pt")
    reviewed = ROOT / "demo29_reviewed.log"
    second = None
    if reviewed.exists():
        events.extend(json.loads(l) for l in reviewed.read_text().splitlines() if l.startswith("{"))
        second = json.loads((DEST / "reviewed.json").read_bytes())
        if second["manifest"] != PIN or second["original"] != spec["git"]:
            raise ValueError("bad continuation")
    path = [e for e in events if e.get("phase") in ("cut", "restart", "final", "completed")]
    if [e["step"] for e in path] != list(range(1, len(path) + 1)) or not all(
        math.isfinite(e["loss"]) for e in path
    ):
        raise ValueError("invalid chronology")
    images = []
    for e in events:
        if "image" not in e:
            continue
        name = e["image"]
        checkpoint, graph, root = read_image(
            name, second if name in ("completed", "alarm") else spec, g, s
        )
        rights = DEST / (name + ".rights.json")
        proof = json.loads(rights.read_bytes())
        parent = e["parent"]
        if (
            sha(rights) != e["lineage"]
            or graph[root]["sha256"] != e["sha256"]
            or proof["graph"] != spec["rights"]
            or graph[root]["parent"] != parent
            or e["cursor"] != checkpoint["cursor"]
            or e["step"] != checkpoint["step"]
            or checkpoint["norms"] != [r["norm"] for r in path[: e["step"]]]
        ):
            raise ValueError("receipt mismatch")
        params = list(checkpoint["model"].values())
        states = [x for slot in checkpoint["optimizer"]["state"].values() for x in slot.values()]
        if (
            sum(t.numel() for t in params) != 126642432
            or not states
            or any(not torch.isfinite(t).all() for t in params + states)
        ):
            raise ValueError("image state")
        opt = checkpoint["optimizer"]
        count = e["step"] if e["step"] <= DENSE else e["step"] - DENSE
        if (
            len(opt["state"]) != len(params)
            or any(group["lr"] != path[e["step"] - 1]["lr"] for group in opt["param_groups"])
            or any(
                slot["step"].item() != count or slot["exp_avg_sq"].min().item() < 0
                for slot in opt["state"].values()
            )
        ):
            raise ValueError("optimizer drift")
        images.append(
            dict(
                **e,
                root=root,
                optimizer_step=count,
                slots=len(opt["state"]),
                bytes=(DEST / (name + ".pt")).stat().st_size,
                parent_sha256=graph[parent]["sha256"] if parent else None,
                data_review="GREEN",
                weight_rights="PENDING",
                release_approved=False
            )
        )
        del checkpoint, params, states, opt
    if not images or images[-1]["step"] != len(path):
        raise ValueError("missing endpoint")

    def stats(block, positions):
        norms = [x["norm"] for x in block]
        seconds = sum(x["seconds"] for x in block)
        return dict(
            steps=len(block),
            seconds=seconds,
            positions=positions,
            throughput=positions / seconds,
            peak_reserved=max(x["peak"][1] for x in block),
            clips=sum(n > 1 for n in norms),
            norm_median=statistics.median(norms),
            norm_max=max(norms),
            first_loss=block[0]["loss"],
            last_loss=block[-1]["loss"],
        )

    end = images[-1]
    return dict(
        spec=spec,
        continuation=second,
        continuation_log=sha(reviewed) if second else None,
        outcome=events[-1]["outcome"],
        complete=len(path) == LAST,
        exact_recovery=True,
        images=images,
        preflight_duplicate=16 * GLOBAL,
        dense=stats(path[:DENSE], end["cursor"]["dense"]),
        supervised=stats(path[DENSE:], end["cursor"]["labels"]),
        all_finite=True,
        raw_log_sha256=sha(ROOT / "demo29.log"),
    )


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
