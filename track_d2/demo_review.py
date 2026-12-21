"""Independent inspection at the sustained clipping review, without new optimizer steps."""

from statistics import median
import json
import math
import torch
from .demo import DEST, ROOT, STORE
from .corpus import sha


def contrast(a, b):
    before, after = a["model"], b["model"]
    delta = 0.0
    norm = 0.0
    max_drift = 0.0
    for k, t in before.items():
        x = float(t.norm())
        y = float((after[k] - t).norm())
        norm += x * x
        delta += y * y
        max_drift = max(max_drift, y / x)
    return dict(relative_l2=math.sqrt(delta / norm), max_tensor_relative_l2=max_drift)


def report():
    history = [
        json.loads(l)
        for l in (ROOT / "demo29.log").read_text().splitlines()
        if l.startswith('{"phase": "final"')
    ]
    blocks = json.loads((STORE / "schedule.json").read_bytes())
    rows = history[-100:]
    if [r["step"] for r in rows] != list(range(55, 155)):
        raise ValueError("review window")
    stats = []
    for part in [rows[:50], rows[50:]]:
        weights = [sum(x[3] for x in blocks[r["step"] - 31]) for r in part]
        stats.append(
            dict(
                clips=sum(r["norm"] > 1 for r in part),
                median_norm=median(r["norm"] for r in part),
                max_norm=max(r["norm"] for r in part),
                weighted_training_loss=sum(r["loss"] * w for r, w in zip(part, weights)) / sum(weights),
            )
        )

    def load(k):
        path = DEST / (k + ".pt")
        if sha(path) != path.with_suffix(".sha256").read_text().strip():
            raise ValueError("changed")
        return torch.load(path, weights_only=True, map_location="cpu", mmap=True)

    d, s, p = map(load, ["step30", "step130", "pause"])
    opt = p["optimizer"]
    if any(int(v["step"]) != 124 or v["exp_avg_sq"].min() < 0 for v in opt["state"].values()):
        raise ValueError("invalid moment or counter")
    return dict(
        windows=stats,
        sft_1_to_100=contrast(d, s),
        sft_101_to_124=contrast(s, p),
        slots=len(opt["state"]),
        counter=124,
        lr=opt["param_groups"][0]["lr"],
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
