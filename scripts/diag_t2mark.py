#!/usr/bin/env python3
"""T2 disc+mark diagnostic: per-step accuracy of (a) the array state and (b) the consumed marks on
dev_ood, under the model's own rollout, and final EM when the marks are replaced by oracle marks.
Usage: diag_t2mark.py <run>   (weights.pt or ckpt.pt)"""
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

name = sys.argv[1]; torch.set_num_threads(6)
d_ = MODEL_CFGS["I"]["d"]
m = build(dict(MODEL_CFGS["I"], pos="rope"))
m.state_emb = torch.nn.Embedding(D.NUM_CLASSES + 1, d_)
m.mark_emb = torch.nn.Embedding(2, d_); m.mark_head = torch.nn.Linear(d_, 2)
run = ROOT / "runs_v2" / name
if (run / "weights.pt").exists():
    sd, src = torch.load(run / "weights.pt", weights_only=True), "weights.pt"
else:
    st = torch.load(run / "ckpt.pt", weights_only=False); sd, src = st["model"], f"ckpt@{st['step']}"
m.load_state_dict(sd); m.eval()
NULL, QS, n = D.NUM_CLASSES, D.QUERY_START, 8
W0 = 1 + n + 1; wsl = slice(W0, W0 + D.MAX_WORD)

def rollout(x, k, oracle_marks):
    x = torch.from_numpy(x)
    with torch.no_grad():
        z0, keep, mm = m.encode(x)
        isl = (x[:, wsl] == D.ALPHA) | (x[:, wsl] == D.BETA)
        v = torch.full((len(x), D.N_QUERY), NULL, dtype=torch.long)
        used = torch.zeros_like(v, dtype=torch.bool); used[:, :n] = True
        marks = torch.zeros_like(isl, dtype=torch.long)
        arrs, mks = [], []
        for i in range(k):
            zi = z0.clone()
            zi[:, QS:QS + D.N_QUERY] += m.state_emb(v)
            zi[:, wsl] += m.mark_emb(marks) * isl[..., None]
            zo = m.R(zi, mm)
            v = torch.where(used, m.decode(zo, mm).argmax(-1), torch.full_like(v, NULL))
            mt = ((isl.long().cumsum(1) <= i + 1) & isl).long()
            pm = m.mark_head(zo[:, wsl]).argmax(-1) * isl
            mks.append((pm == mt).all(1).numpy())
            marks = mt if oracle_marks else pm
            arrs.append(v[:, :n].numpy())
    return arrs, mks

res = {"run": name, "weights": src}
a = B.load("dev_ood", 2)
x, y, d = a["tokens"].astype(np.int64), a["labels"].astype(np.int64), a["difficulty"]
for dd in np.unique(d):
    idx = np.where(d == dd)[0]
    tr = B.trace_labels(x[idx], 2, int(dd))[:, :, :n]
    arrs, mks = rollout(x[idx], int(dd), False)
    res[f"d{dd}_array_ok_by_step"] = [round(float((arrs[i] == tr[:, i]).all(1).mean()), 3) for i in range(int(dd))]
    res[f"d{dd}_marks_ok_by_step"] = [round(float(mks[i].mean()), 3) for i in range(int(dd))]
    arrs_o, _ = rollout(x[idx], int(dd), True)
    res[f"d{dd}_EM_oracle_marks"] = round(float((arrs_o[-1] == y[idx, :n]).all(1).mean()), 3)
import random  # noqa: E402
rng = random.Random(4242)
for L in (10, 12, 16):  # fresh words longer than any split (MAX_WORD = 16)
    ex = [B.gen(rng, 2, L) for _ in range(500)]
    xs = np.array([e.tokens for e in ex], np.int64); ys = np.array([e.label for e in ex], np.int64)
    arrs, _ = rollout(xs, L, False)
    res[f"fresh_L{L}_EM"] = round(float((arrs[-1] == ys[:, :n]).all(1).mean()), 3)
(REPO / "reports" / "diag" / f"t2mark_{name}.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=0))
