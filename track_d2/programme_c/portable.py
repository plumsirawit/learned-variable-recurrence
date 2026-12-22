"""Print a reproducible offline job specification. No launch, model or network."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from .estimate import STAGES, REPORT

BASE = Path(__file__).resolve().parent


def plan():
    pin = json.loads((REPORT / "reordered.json").read_bytes())["science"]
    return dict(schema="programme-c/preflight-1", execution=False, science=pin,
                engine_sha256=sha256((BASE / "model.py").read_bytes()).hexdigest(),
                snapshot=None, vocabulary=None, goal_limit=None, peak_lr=None, search_seeds=None,
                initialization="random", global_batch=64, proposed_passes=4, checkpoints=[1,2,4],
                jobs=[dict(stage=letter, seed=seed, arm=arm)
                      for letter, arms in zip("ABC",STAGES,strict=True)
                      for seed in (1,2) for arm in arms])


def slot(index):
    data = plan()
    if type(index) is not int or not 0 <= index < len(data["jobs"]):
        raise ValueError("invalid principal slot")
    expected = json.loads((REPORT / "portable.json").read_bytes())
    if data != expected or data["execution"]:
        raise ValueError("unreviewed plan")
    return dict(slot=index, execution=False, **data["jobs"][index],
                manifest=sha256(json.dumps(data,sort_keys=True).encode()).hexdigest())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("expect one zero-based slot index for offline validation")
    print(json.dumps(slot(int(sys.argv[1])), sort_keys=True))
