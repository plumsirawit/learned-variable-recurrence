#!/usr/bin/env python3
"""Evaluate a finished run on dev (IID + OOD):  python scripts/evaluate.py --run I-A-s17
Writes $LVR_STORE/runs/<id>/eval_dev.json and the small versioned copy reports/runs/<id>.json.
Locked test is never opened here."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr import bench  # noqa: E402
from lvr.evaluation import full_eval, parity_check, to_dev  # noqa: E402
from lvr.models import Untied, build  # noqa: E402
from lvr.resources import REPO, ROOT, apply_thread_caps, current_caps  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--ckpt", default=None, help="checkpoint name (default best.pt if present else final.pt)")
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    caps = current_caps()
    apply_thread_caps(caps.threads)
    torch.set_num_threads(caps.threads)
    rdir = ROOT / "runs" / a.run
    name = a.ckpt or ("best.pt" if (rdir / "checkpoints" / "best.pt").exists() else "final.pt")
    ck = torch.load(rdir / "checkpoints" / name, map_location=a.device, weights_only=False)
    cfg = ck["cfg"]
    m = build(cfg["model"]).to(a.device)
    m.load_state_dict(ck["model"])
    m.eval()
    t0 = time.time()
    res = {"run_id": a.run, "ckpt": name, "arch": cfg["arch"], "params": m.n_params(),
           "head_params": sum(p.numel() for n, p in m.named_parameters() if n.startswith("H.")),
           "train_state": {k: ck["state"][k] for k in ("updates", "flops", "phys_flops", "examples", "active_s")},
           "budget_flops": cfg["budget_flops"]}
    if "teacher_flops" in ck["state"]:
        res["train_state"]["teacher_flops"] = ck["state"]["teacher_flops"]
    arrays = {}
    for split in ("dev_iid", "dev_ood"):
        st = to_dev(bench.load(split), a.device)
        res[split] = full_eval(m, st, split, arrays)
        if not isinstance(m, Untied) and split == "dev_iid":
            res["parity_max_abs_diff"] = parity_check(m, st[0][:256])
    res["eval_wall_s"] = time.time() - t0
    import numpy as np
    np.savez_compressed(rdir / "per_example_dev.npz", **arrays)
    (rdir / "eval_dev.json").write_text(json.dumps(res, indent=1))
    out = REPO / "reports" / "runs"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.run}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(headline(res)))


def headline(res) -> dict:
    h = {"run": res["run_id"], "params": res["params"]}
    for split in ("dev_iid", "dev_ood"):
        r = res[split]
        if "untied" in r:
            h[split] = round(r["untied"]["macro_em"], 4)
            h[f"{split}_gflops"] = round(r["untied"]["mean_flops"] / 1e9, 3)
        else:
            best = max(r["static"].items(), key=lambda kv: kv[1]["macro_em"])
            pol = r["policy"]["0"]
            h[split] = {"policy_em": round(pol["macro_em"], 4), "policy_gflops": round(pol["mean_flops"] / 1e9, 3),
                        "shuffled_em": round(pol["shuffled_within_task"]["macro_em"], 4),
                        "best_static": best[0], "best_static_em": round(best[1]["macro_em"], 4),
                        "best_static_gflops": round(best[1]["mean_flops"] / 1e9, 3),
                        "oracle_ub": round(r["oracle"]["upper_bound_em_macro"], 4)}
    return h


if __name__ == "__main__":
    main()
