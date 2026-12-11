#!/usr/bin/env python3
"""Phase 0 overfit/smoke test: each family trains on a fixed 128-example set (32 per task)
and must reach near-perfect train exact match.  Also exercises checkpoint/resume.
    python scripts/overfit.py --device cuda --updates 400 [--families U,I,II,III]
Results -> reports/overfit.json.  Uses run ids prefixed `smoke-` (not part of the ledger)."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.evaluation import eval_schedule  # noqa: E402
from lvr.models import Untied  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402
from lvr.training import Run, exact_match  # noqa: E402

STAGES = {
    "U": [{"objective": "ce", "until": 1.0}],
    "I": [{"objective": "fixed", "until": 0.6}, {"objective": "g1exact_head", "from": 0.6, "until": 0.75},
          {"objective": "g1exact_joint", "from": 0.75, "until": 1.0}],
    "II": [{"objective": "fixed", "until": 0.6}, {"objective": "pg_head", "from": 0.6, "until": 0.75},
           {"objective": "pg_joint", "from": 0.75, "until": 1.0}],
    "III": [{"objective": "fixed", "until": 0.6}, {"objective": "pg_head", "from": 0.6, "until": 0.75},
            {"objective": "pg_joint", "from": 0.75, "until": 1.0}],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--updates", type=int, default=400)
    ap.add_argument("--families", default="U,I,II,III")
    ap.add_argument("--lr", type=float, default=1e-3)
    a = ap.parse_args()
    out = {}
    for fam in a.families.split(","):
        rid = f"smoke-{fam}"
        shutil.rmtree(ROOT / "runs" / rid, ignore_errors=True)
        cfg = {"run_id": rid, "model": MODEL_CFGS[fam], "arch": fam, "seed": 17, "lr": a.lr,
               "microbatch": 32, "stages": STAGES[fam], "pool_limit": 32, "eval_every_frac": 10,
               "lam": 0.0, "mu": 0.2, "gamma": 0.01}
        # budget so that ~`updates` updates happen: estimate FLOPs/update with 1 probe update
        cfg["budget_flops"] = 1e30
        probe = Run(cfg, a.device)
        probe.step(0.5, STAGES[fam][0])
        per_update = probe.state["flops"]
        shutil.rmtree(ROOT / "runs" / rid, ignore_errors=True)
        cfg["budget_flops"] = per_update * a.updates
        run = Run(cfg, a.device)
        s1 = run.run_chunk(max_seconds=20)          # interrupt early -> resume
        run2 = Run(cfg, a.device)                   # fresh process-equivalent resume
        resumed_ok = run2.state["updates"] == run.state["updates"] and run2.sampler.cursor == run.sampler.cursor
        s2 = run2.run_chunk(max_seconds=3600)
        m = run2.model.eval()
        x, y, _ = run2.sampler.next()
        res = {"status": [s1, s2], "resumed_ok": resumed_ok, "updates": run2.state["updates"],
               "params": m.n_params()}
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16, enabled=a.device == "cuda"):
            if isinstance(m, Untied):
                res["train_em"] = float(exact_match(m(x), y).float().mean())
            else:
                best = 0.0
                for k in range(1, max(m.node_K) + 1):
                    sch = torch.tensor([min(k, K) for K in m.node_K], device=x.device).expand(len(x), -1)
                    em, _ = eval_schedule(m, x, y, sch)
                    best = max(best, float(em.float().mean()))
                res["train_em_best_uniform_schedule"] = best
                from lvr.evaluation import policy_schedules
                sch = policy_schedules(m, x, 0.0)
                em, _ = eval_schedule(m, x, y, sch)
                res["train_em_policy"] = float(em.float().mean())
                res["policy_mean_sched"] = sch.float().mean(0).tolist()
        out[fam] = res
        print(fam, json.dumps(res), flush=True)
    p = REPO / "reports" / "overfit.json"
    prev = json.loads(p.read_text()) if p.exists() else {}
    prev[a.device] = out
    p.write_text(json.dumps(prev, indent=1))


if __name__ == "__main__":
    main()
