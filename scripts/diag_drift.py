#!/usr/bin/env python3
"""v2-B diagnostic (no training): why does trace-supervised Gate I on T1 stop extrapolating
beyond ~2x the training length?  Rolls out R for K iterations on dev examples, decodes every
iteration, and reports, per iteration t:
  - roll:  decoded vertex == true vertex after t hops (T1 has no terminal, so this is defined for all t)
  - local: decoded(t) == succ(decoded(t-1)), i.e. the step is applied correctly to what the model
           itself believed at t-1 (separates "step breaks" from "error propagates")
  - norm:  mean ||z_t|| over query slot 0;  cos: cos(z_t, z_{t-1}) at slot 0
Usage: diag_drift.py <run_name> [K=20] [split=dev_far]
"""
import json
import os
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr import bench_v2 as B  # noqa: E402
from lvr import data as D  # noqa: E402
from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.models import build  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402


def main():
    name = sys.argv[1]
    K = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    split = sys.argv[3] if len(sys.argv) > 3 else "dev_far"
    torch.set_num_threads(4)
    run = ROOT / "runs_v2" / name
    spec = json.loads((run / "result.json").read_text())["spec"]
    task = spec["task"]
    assert task == 1 and spec["model"] == "I"
    m = build(dict(MODEL_CFGS["I"], pos="rope"))
    m.load_state_dict(torch.load(run / "weights.pt", weights_only=True))
    m.eval()
    a = B.load(split, task)
    x = a["tokens"].astype(np.int64)[:1000]
    n = B.TASKS[task]["kw"]["n"]
    succ = np.array([[t[2 + 2 * v] - D.NUM0 for v in range(n)] for t in x])
    tr = B.trace_labels(x, task, K)[:, :, 0]                     # [N, K]
    xt = torch.from_numpy(x)
    with torch.no_grad():
        z, keep, mm = m.encode(xt)
        prev_pred, prev_z = None, None
        start = x[:, 1 + 2 * n + 1] - D.NUM0
        rows = []
        for t in range(1, K + 1):
            z = m.R(z, mm)
            pred = m.decode(z, mm).argmax(-1)[:, 0].numpy()
            base = start if prev_pred is None else prev_pred
            ok = base < n  # model may emit an out-of-range class; count such steps as wrong
            local = ok & (pred == succ[np.arange(len(x)), np.minimum(base, n - 1)])
            zq = z[:, D.QUERY_START]
            norm = float(zq.norm(dim=-1).mean())
            cos = float(torch.nn.functional.cosine_similarity(zq, prev_z, dim=-1).mean()) if prev_z is not None else float("nan")
            rows.append({"t": t, "roll": round(float((pred == tr[:, t - 1]).mean()), 3),
                         "local": round(float(local.mean()), 3), "norm": round(norm, 2), "cos": round(cos, 3)})
            prev_pred, prev_z = pred, zq
    out = {"run": name, "split": split, "K": K, "rows": rows}
    p = REPO / "reports" / "diag" / f"drift_{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1))
    print(f"{'t':>3} {'roll':>6} {'local':>6} {'norm':>7} {'cos':>6}")
    for r in rows:
        print(f"{r['t']:>3} {r['roll']:>6} {r['local']:>6} {r['norm']:>7} {r['cos']:>6}")


if __name__ == "__main__":
    main()
