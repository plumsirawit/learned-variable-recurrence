"""Count a hypothetical single student. Does not allocate a model."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


import json
from track_d.model import Config, parameter_count
from .bpe import E, evidence


def projection():
    desired = parameter_count(Config(16384, 768, 12, 16, 2048, 2048))
    logs = list(map(json.loads, (E / "restart.jsonl").read_text().splitlines()))
    if not logs[-1]["recovered"]:
        raise ValueError("recovery gate")
    small = parameter_count(Config(**logs[-1]["spec"]["model"]))
    scale = small / desired
    dense = [r for r in logs if r.get("dense")]
    slowest = min(r["dense"] / r["seconds"] for r in dense if r["end"] <= 32)
    human = [r for r in logs if r.get("labels")]
    response = min(r["labels"] / r["seconds"] for r in human)
    steps = evidence("supervised")["updates"]
    labels = sum(v["trained"] for v in evidence("supervised")["kinds"].values())
    n = sum(evidence("mix")["predictions"].values())
    if n != 20480 * 98304:
        raise ValueError("fit budget")
    cases = []
    for penalty in (1, 2):
        rate = slowest * scale / penalty
        # Account for the larger label cost or the rate of small updates.
        train_s = n / rate
        sft_s = (
            max(labels / response, steps * max(r["seconds"] / r["batches"] for r in human))
            * penalty
            / scale
        )
        # 81 periodic dense and 3 periodic SFT saves, both phase endpoints,
        # reserve two more for pauses. Project by parameter ratio.
        save_s = 88 * max(r.get("save_s", 0) for r in logs) * penalty / scale
        wall = (train_s + sft_s + save_s) * 1.3 / 3600
        cases.append(
            dict(
                penalty=penalty,
                tps=rate,
                train_s=train_s,
                sft_s=sft_s,
                save_s=save_s,
                wall_h_with_margin=wall,
                gpu_h_with_margin=3 * wall,
            )
        )
    return dict(
        parameters=desired,
        measured_parameters=small,
        steps=20480,
        supervised=steps,
        targets=labels,
        dense=n,
        scenarios=cases,
    )


if __name__ == "__main__":
    print(json.dumps(projection(), indent=2))
