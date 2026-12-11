"""P0 run matrix -> configs/runs/<run_id>.json.

Budget anchor B = logical training FLOPs of U at 6,000 updates x 128 (spec 7.1), computed
analytically (3x forward).  All students are matched to B (+-10%); I/II/III adaptive runs
warm-start from the 0.60*B milestone of their same-topology fixed control (60% warmup /
15% head-only / 25% joint, measured in FLOPs).  The fixed control continued to 1.0*B is
the equal-additional-training control."""
from __future__ import annotations

import json

from .configs import MODEL_CFGS
from .models import build, fwd_flops
from .resources import REPO, ROOT

U_UPDATES, BATCH = 6000, 128
T_UPDATES = 12000
RUNDIR = REPO / "configs" / "runs"


def budget_B() -> float:
    return U_UPDATES * BATCH * 3.0 * fwd_flops(build(MODEL_CFGS["U"]))


def teacher_budget() -> float:
    return T_UPDATES * BATCH * 3.0 * fwd_flops(build(MODEL_CFGS["T"]))


def base(run_id, model, seed, budget, stages, **kw):
    c = {"run_id": run_id, "model": MODEL_CFGS[model], "arch": model, "seed": seed,
         "budget_flops": budget, "lr": 3e-4, "microbatch": 32, "stages": stages,
         "eval_every_frac": 0.1, "protocol_version": "v1"}
    c.update(kw)
    return c


def p0_runs(seed: int = 17) -> list[dict]:
    B = budget_B()
    s = f"s{seed}"
    ck = lambda rid, name: str(ROOT / "runs" / rid / "checkpoints" / name)  # noqa: E731
    runs = [
        base(f"U-{s}", "U", seed, B, [{"objective": "ce", "until": 1.0}]),
        base(f"I-F-{s}", "I", seed, B, [{"objective": "fixed", "until": 1.0}], milestones=[0.6]),
        base(f"II-F-{s}", "II", seed, B, [{"objective": "fixed", "until": 1.0}], milestones=[0.6]),
        base(f"III-F-{s}", "III", seed, B, [{"objective": "fixed", "until": 1.0}], milestones=[0.6]),
        base(f"I-A-{s}", "I", seed, B,
             [{"objective": "g1exact_head", "from": 0.6, "until": 0.75},
              {"objective": "g1exact_joint", "from": 0.75, "until": 1.0}],
             parent=ck(f"I-F-{s}", "milestone_0.60.pt"), lam=0.1, mu=0.2, gamma=0.01),
        base(f"II-A-{s}", "II", seed, B,
             [{"objective": "pg_head", "from": 0.6, "until": 0.75},
              {"objective": "pg_joint", "from": 0.75, "until": 1.0}],
             parent=ck(f"II-F-{s}", "milestone_0.60.pt"), lam=0.1, gamma=0.01),
        base(f"III-A-{s}", "III", seed, B,
             [{"objective": "pg_head", "from": 0.6, "until": 0.75},
              {"objective": "pg_joint", "from": 0.75, "until": 1.0}],
             parent=ck(f"III-F-{s}", "milestone_0.60.pt"), lam=0.1, gamma=0.01),
        base(f"T-{s}", "T", seed, teacher_budget(), [{"objective": "ce", "until": 1.0}],
             max_updates=T_UPDATES, patience=5, eval_every_frac=500 / T_UPDATES),
    ]
    return runs


def write(runs: list[dict]) -> None:
    RUNDIR.mkdir(parents=True, exist_ok=True)
    for r in runs:
        p = RUNDIR / f"{r['run_id']}.json"
        if p.exists() and json.loads(p.read_text()) != r:
            raise SystemExit(f"{p} exists with different content: configs are immutable; new run_id needed")
        p.write_text(json.dumps(r, indent=1))
