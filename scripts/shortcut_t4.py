#!/usr/bin/env python3
"""T4 shortcut diagnostics (spec 4): non-iterative baselines that cannot trace the chain.
  1. heuristics: random terminal with in-degree>=1; max-in-degree terminal
  2. learned linear (multinomial logistic) on one-hot (vertex, successor) table + start
  3. learned 'bag' MLP (one hidden layer) on the same features
Trained on the T4 train pool, evaluated on dev IID/OOD.  -> reports/shortcut_t4.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402

from lvr import bench  # noqa: E402
from lvr import data as D  # noqa: E402
from lvr.resources import REPO  # noqa: E402


def feats(tokens: np.ndarray) -> torch.Tensor:
    succ = tokens[:, 2:66:2].astype(np.int64)                      # [n,32] successor tokens
    s = np.where(succ == D.TERM, 32, succ - D.NUM0)                # 0..31 or 32 = terminal
    start = tokens[:, 66].astype(np.int64) - D.NUM0
    n = len(tokens)
    x = np.zeros((n, 32 * 33 + 32), np.float32)
    x[np.arange(n)[:, None], np.arange(32)[None] * 33 + s] = 1
    x[np.arange(n), 32 * 33 + start] = 1
    return torch.from_numpy(x)


def heuristics(tokens, labels):
    succ = tokens[:, 2:66:2].astype(np.int64)
    term = succ == D.TERM
    tgt = np.where(term, -1, succ - D.NUM0)
    indeg = np.stack([(tgt == v).sum(1) for v in range(32)], 1)
    y = labels[:, 0]
    cand = term & (indeg >= 1)
    rand = np.where(cand[np.arange(len(y)), y], 1 / cand.sum(1).clip(1), 0).mean()
    score = np.where(term, indeg, -1)
    top = score == score.max(1, keepdims=True)
    maxin = np.where(top[np.arange(len(y)), y], 1 / top.sum(1), 0).mean()
    return {"random_candidate_terminal": float(rand), "max_indegree_terminal": float(maxin)}


def train(model, x, y, xv, steps=3000, lr=3e-3):
    opt = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-5)
    g = torch.Generator().manual_seed(0)
    for i in range(steps):
        idx = torch.randint(0, len(x), (512,), generator=g)
        loss = nn.functional.cross_entropy(model(x[idx]), y[idx])
        opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        return {k: v for k, v in [("train_acc", float((model(x[:20000]).argmax(1) == y[:20000]).float().mean()))]}


def main():
    torch.manual_seed(0)
    torch.set_num_threads(4)
    tr = bench.load("train", tasks=(4,))[4]
    x, y = feats(tr["tokens"]), torch.from_numpy(tr["labels"][:, 0].astype(np.int64))
    out = {}
    for split in ("dev_iid", "dev_ood"):
        a = bench.load(split, tasks=(4,))[4]
        out[split] = {"heuristics": heuristics(a["tokens"], a["labels"])}
    models = {"linear": nn.Linear(x.shape[1], 32),
              "bag_mlp": nn.Sequential(nn.Linear(x.shape[1], 512), nn.ReLU(), nn.Linear(512, 32))}
    for name, m in models.items():
        info = train(m, x, y, None)
        for split in ("dev_iid", "dev_ood"):
            a = bench.load(split, tasks=(4,))[4]
            xv, yv = feats(a["tokens"]), torch.from_numpy(a["labels"][:, 0].astype(np.int64))
            with torch.no_grad():
                pred = m(xv).argmax(1)
            acc = (pred == yv).float()
            dif = a["difficulty"]
            out[split][name] = {"acc": float(acc.mean()), **info,
                                "by_h": {int(h): float(acc[torch.from_numpy(dif == h)].mean()) for h in np.unique(dif)}}
    (REPO / "reports" / "shortcut_t4.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({s: {k: (v if k == "heuristics" else v["acc"]) for k, v in d.items()} for s, d in out.items()}, indent=1))


if __name__ == "__main__":
    main()
