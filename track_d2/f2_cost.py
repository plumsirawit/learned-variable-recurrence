"""Count the hypothetical one-pass demonstrator, with zero target allocation."""

import json

from track_d.model import Config, parameter_count
from .f2_scan import REPORT
from .f2_data import evidence


def estimate():
    packed = evidence("packed")
    target = Config(8192, 768, 12, 17, 2048, 4096)
    n = parameter_count(target)
    logs = list(map(json.loads, (REPORT / "gpu.jsonl").read_text().splitlines()))
    spec = logs[-1]["spec"]
    if (
        not logs[-1]["recovered"]
        or spec["representation"] != "F2"
        or spec["identities"]["files"] != packed["files"]
    ):
        raise ValueError("unverified system")
    small = parameter_count(Config(**spec["model"]))
    batch = spec["global_dense"]
    steps, tail = divmod(packed["dense_positions"] - 1, batch)
    dense = [r for r in logs if r.get("dense") and r["end"] <= 32]
    sft = [r for r in logs if r.get("labels")]
    dense_rate = min(r["dense"] / r["seconds"] for r in dense)
    sft_update = max(r["seconds"] / r["batches"] for r in sft)
    save = max(r.get("save_s", 0) for r in logs)
    ratio = n / small
    control = [r for r in logs if r.get("part") == "control" and "norms" in r]
    diagnostics = [
        dict(
            end=r["end"],
            throughput=(r["dense"] or r["labels"]) / r["seconds"],
            clips=sum(x > 1 for x in r["norms"]),
            steps=len(r["norms"]),
            peak=r["peak_bytes"][1],
        )
        for r in control
    ]
    seconds = ratio * ((steps + 16) * batch / dense_rate + packed["updates"] * sft_update + 13 * save)
    return dict(
        target=n,
        smoke=small,
        observed=diagnostics,
        steps=steps,
        predictions=steps * batch,
        tail=tail,
        wall_s_30pct=1.3 * seconds,
        gpu_h_30pct=3 * 1.3 * seconds / 3600,
        half_rate_gpu_h=6 * 1.3 * seconds / 3600,
        sft_updates=packed["updates"],
        dense_rate_projection=dense_rate / ratio,
    )


if __name__ == "__main__":
    print(json.dumps(estimate(), indent=2))
