#!/usr/bin/env python3
"""Step-1 token error on T3 dev_ood (depth 3) for a rewrite run, by (subtree height, preceding token kind,
parent-is-root). Usage: diag_t3ctx.py <run>"""
import os, sys
from collections import Counter
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa
import diag_t3rw as G  # noqa
from lvr import bench_v2 as B, data as D  # noqa
from lvr.configs import MODEL_CFGS  # noqa
from lvr.models import build  # noqa
from lvr.resources import ROOT  # noqa
name = sys.argv[1]; torch.set_num_threads(4)
m = build(dict(MODEL_CFGS["I"], pos="rope")); m.state_emb = torch.nn.Embedding(33, 192)
m.rw_head = torch.nn.Linear(192, D.VOCAB_SIZE)
m.load_state_dict(torch.load(ROOT / "runs_v2" / name / "weights.pt", weights_only=True)); m.eval()
a = B.load("dev_ood", 3); x = a["tokens"].astype(np.int64)
with torch.no_grad():
    rl = np.concatenate([m.rw_head(m.R(*[m.encode(torch.from_numpy(x[i:i+512]))[j] for j in (0, 2)])[:, 1:72]).argmax(-1).numpy()
                         for i in range(0, len(x), 512)])
t = G.reduce_once(x)[:, 1:72]; live = x[:, 1:72] != 0; pred = np.where(live, rl, 0)
OPS = G.OPS; err, tot, exb = Counter(), Counter(), Counter()
for b in range(len(x)):
    tk = x[b, 1:72]; H, Par = {}, {}
    def parse(j, par):
        Par[j] = par
        if tk[j] in OPS:
            ja, ha = parse(j + 1, j); jb, hb = parse(ja, j); H[j] = 1 + max(ha, hb); return jb, H[j]
        H[j] = 0; return j + 1, 0
    parse(0, -1)
    for j in range(int(live[b].sum())):
        key = (H[j], "root" if j == 0 else ("after_op" if tk[j-1] in OPS else "after_num"),
               "par=root" if Par[j] == 0 else "")
        tot[key] += 1; err[key] += pred[b, j] != t[b, j]
for k in sorted(tot): print(k, tot[k], round(err[k] / tot[k], 3))
