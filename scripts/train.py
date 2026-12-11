#!/usr/bin/env python3
"""Run one chunk of a run:  python scripts/train.py --run U-s17 [--max-seconds 900] [--device cuda]
Writes $LVR_STORE/runs/<id>/status.json with the chunk status; resumable."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr import bench  # noqa: E402
from lvr.evaluation import eval_schedule, policy_schedules, to_dev  # noqa: E402
from lvr.models import Untied  # noqa: E402
from lvr.resources import REPO, apply_thread_caps, current_caps  # noqa: E402
from lvr.training import Run, exact_match  # noqa: E402

CURVE_N = 512   # dev IID examples per task used for training curves


def make_eval_fn(device):
    dev = bench.load("dev_iid")
    sub = {t: {k: v[:CURVE_N] for k, v in a.items()} for t, a in dev.items()}
    x, y, tk, df = to_dev(sub, device)
    full = to_dev(dev, device) if True else None

    def macro(em, tks):
        return float(sum(em[tks == t].float().mean() for t in tks.unique()) / len(tks.unique()))

    @torch.no_grad()
    def fn(run: Run, frac: float):
        m = run.model.eval()
        rec = {"eval_frac": frac, "u": run.state["updates"], "ex": run.state["examples"],
               "flops": run.state["flops"]}
        if isinstance(m, Untied):
            if run.cfg.get("patience"):           # teacher: full dev IID for early stopping
                xf, yf, tf, _ = full
                ems = []
                for i in range(0, len(xf), 512):
                    with torch.autocast("cuda", dtype=torch.bfloat16, enabled=xf.is_cuda):
                        ems.append(exact_match(m(xf[i:i + 512]), yf[i:i + 512]))
                rec["dev_iid_macro"] = macro(torch.cat(ems), tf)
            else:
                with torch.autocast("cuda", dtype=torch.bfloat16, enabled=x.is_cuda):
                    rec["dev_iid_macro"] = macro(exact_match(m(x), y), tk)
        else:
            for name, s in {"max": [K for K in m.node_K], "min": [1] * len(m.node_K)}.items():
                sch = torch.tensor(s, device=x.device).expand(len(x), -1)
                em, _ = eval_schedule(m, x, y, sch)
                rec[f"dev_iid_macro_{name}"] = macro(em, tk)
            sch = policy_schedules(m, x, 0.0)
            em, _ = eval_schedule(m, x, y, sch)
            rec["dev_iid_macro_policy"] = macro(em, tk)
            rec["policy_mean_sched"] = sch.float().mean(0).tolist()
        run.log(rec)
        m.train()
        if run.cfg.get("patience"):
            v = rec["dev_iid_macro"]
            if v > run.state["best_dev"]:
                run.state["best_dev"], run.state["bad_checks"] = v, 0
                run.save("best.pt")
            else:
                run.state["bad_checks"] += 1
                if run.state["bad_checks"] >= run.cfg["patience"]:
                    return "early_stop"
        return None

    return fn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--max-seconds", type=float, default=900)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    caps = current_caps()
    apply_thread_caps(caps.threads)
    torch.set_num_threads(caps.threads)
    cfg = json.loads((REPO / "configs" / "runs" / f"{a.run}.json").read_text())
    if a.device == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = True
    t0 = time.time()
    run = Run(cfg, a.device)
    status = run.run_chunk(a.max_seconds, make_eval_fn(a.device))
    peak = torch.cuda.max_memory_reserved() / 2 ** 30 if a.device == "cuda" else 0.0
    st = {"status": status, "updates": run.state["updates"], "flops": run.state["flops"],
          "frac": run.state["flops"] / cfg["budget_flops"], "examples": run.state["examples"],
          "active_s": run.state["active_s"], "peak_reserved_gib": peak,
          "profile": caps.profile, "chunk_wall_s": time.time() - t0, "time": time.strftime("%FT%T%z")}
    prev = run.dir / "status.json"
    hist = json.loads(prev.read_text()).get("chunks", []) if prev.exists() else []
    st["chunks"] = hist + [{k: st[k] for k in ("status", "frac", "chunk_wall_s", "peak_reserved_gib", "profile")}]
    (run.dir / "status.json").write_text(json.dumps(st, indent=1))
    print(json.dumps({k: v for k, v in st.items() if k != "chunks"}))


if __name__ == "__main__":
    main()
