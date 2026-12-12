#!/usr/bin/env python3
"""Shortcut audit for v2 T4 (fixed distractor terminals): heuristic floors per hop count, and a
learned bag-of-edges MLP (no multi-hop structure). Usage: shortcut_t4_v2.py n m"""
import json, random, sys
from pathlib import Path
import numpy as np
import torch
from torch import nn
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import data as D  # noqa: E402

n, m = int(sys.argv[1]), int(sys.argv[2])
H = list(range(1, 9))


def make(seed, N):
    rng = random.Random(seed)
    ex = [D.gen_t4(rng, rng.choice(H), n=n, fixed_terms=m) for _ in range(N)]
    t = np.array([e.tokens for e in ex]); y = np.array([e.label[0] for e in ex]); d = np.array([e.difficulty for e in ex])
    return t, y, d


def heur(t, y, d):
    succ = t[:, 2:2 + 2 * n:2]
    term = succ == D.TERM
    tgt = np.where(term, -1, succ - D.NUM0)
    indeg = np.stack([(tgt == v).sum(1) for v in range(n)], 1)
    cand = term & (indeg >= 1)
    r = np.where(cand[np.arange(len(y)), y], 1 / cand.sum(1).clip(1), 0)
    sc = np.where(term, indeg, -1); top = sc == sc.max(1, keepdims=True)
    mi = np.where(top[np.arange(len(y)), y], 1 / top.sum(1), 0)
    return {int(h): {"rand_cand_term": round(float(r[d == h].mean()), 3), "max_indeg_term": round(float(mi[d == h].mean()), 3),
                     "n_terms": round(float(term[d == h].sum(1).mean()), 2)} for h in H}


def feats(t):
    succ = t[:, 2:2 + 2 * n:2]
    s = np.where(succ == D.TERM, n, succ - D.NUM0)
    st = t[:, 1 + 2 * n + 1] - D.NUM0
    x = np.zeros((len(t), n * (n + 1) + n), np.float32)
    x[np.arange(len(t))[:, None], np.arange(n)[None] * (n + 1) + s] = 1
    x[np.arange(len(t)), n * (n + 1) + st] = 1
    return torch.from_numpy(x)


torch.manual_seed(0); torch.set_num_threads(4)
tr, ytr, _ = make(1, 100000); te, yte, dte = make(2, 8000)
print(json.dumps({"heuristics": heur(te, yte, dte)}))
x, y = feats(tr), torch.from_numpy(ytr); xv = feats(te)
res = {}
for name, mdl in [("linear", nn.Linear(x.shape[1], 32)),
                  ("mlp", nn.Sequential(nn.Linear(x.shape[1], 512), nn.ReLU(), nn.Linear(512, 32)))]:
    opt = torch.optim.Adam(mdl.parameters(), lr=3e-3)
    for i in range(3000):
        idx = torch.randint(0, len(x), (512,))
        loss = nn.functional.cross_entropy(mdl(x[idx]), y[idx]); opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        acc = (mdl(xv).argmax(1).numpy() == yte)
    res[name] = {int(h): round(float(acc[dte == h].mean()), 3) for h in H}
print(json.dumps({"learned": res}))
