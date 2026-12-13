#!/usr/bin/env python3
"""Does a disc T1 model read the HOPS value token? Re-evaluate dev_far (oracle depth k = h) with the
num(h) token replaced by num(r) for r in {1..4} (values seen in training) and by its true value.
Usage: diag_hoptoken.py <run>"""
import json, os, sys
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402
from lvr import bench_v2 as B, data as D  # noqa: E402
from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.models import build  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402

name = sys.argv[1]; torch.set_num_threads(4)
DISC = "disc" in name  # otherwise: continuous-state Gate I (v2-A), z_t = R(z_{t-1})
m = build(dict(MODEL_CFGS["I"], pos="rope"))
if DISC:
    m.state_emb = torch.nn.Embedding(D.NUM_CLASSES + 1, MODEL_CFGS["I"]["d"])
m.load_state_dict(torch.load(ROOT / "runs_v2" / name / "weights.pt", weights_only=True)); m.eval()
NULL, QS = D.NUM_CLASSES, D.QUERY_START

def rollout(x, k):
    if not DISC:
        with torch.no_grad():
            z, keep, mm = m.encode(torch.from_numpy(x))
            for _ in range(k):
                z = m.R(z, mm)
            return m.decode(z, mm).argmax(-1)[:, 0].numpy()
    with torch.no_grad():
        z0, keep, mm = m.encode(torch.from_numpy(x))
        v = torch.full((len(x), D.N_QUERY), NULL, dtype=torch.long)
        used = torch.zeros_like(v, dtype=torch.bool); used[:, 0] = True
        for _ in range(k):
            zi = z0.clone(); zi[:, QS:QS + D.N_QUERY] += m.state_emb(v)
            v = torch.where(used, m.decode(m.R(zi, mm), mm).argmax(-1), torch.full_like(v, NULL))
    return v[:, 0].numpy()

res = {"run": name}
for sp in ("dev_ood", "dev_far"):
    a = B.load(sp, 1)
    x, y, d = a["tokens"].astype(np.int64), a["labels"].astype(np.int64), a["difficulty"]
    hp = np.argmax(x == D.HOPS, axis=1) + 1
    for r in (None, 1, 2, 3, 4):
        xx = x.copy()
        if r is not None:
            xx[np.arange(len(x)), hp] = D.NUM0 + r
        acc = [float((rollout(xx[d == v], int(v)) == y[d == v, 0]).mean()) for v in np.unique(d)]
        res[f"{sp}_hop={'true' if r is None else r}"] = round(float(np.mean(acc)), 4)
(REPO / "reports" / "diag" / f"hoptoken_{name}.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res))
