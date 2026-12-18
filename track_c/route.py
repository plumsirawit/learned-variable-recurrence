"""C04. Predict the value of the final call from earlier failed calls."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

from analyze import Index, SEEDS, load


def prefix(row):
    stages = [row["r"][i] for i in [0, 1, 2, 3, 6, 5]] + [row["p"]]
    hb = ns = 0
    for status, h, t in stages:
        hb += h
        ns += t
        if status == "ok":
            return True, hb, ns, []
    return False, hb, ns, [a[1] for a in stages]


def threshold(scores, positives):
    s = np.sort(scores[positives])
    return s[len(s)//20] if len(s) else -np.inf


class Features:
    """Materialize binary goal features only for the indexed minibatch."""
    def __init__(self, indices, dim, extra=None):
        self.indices = indices
        self.dim = dim
        self.extra = extra
        self.shape = len(indices), dim + (0 if extra is None else extra.shape[1])

    def __getitem__(self, ids):
        batch = np.zeros((len(ids), self.shape[1]), "f")
        for i,j in enumerate(ids):
            batch[i,self.indices[j]] = 1
        if self.extra is not None:
            batch[:,self.dim:] = self.extra[ids]
        return batch


def train(x, ids, y, log_cost, seed):
    n, dim = len(ids), x.shape[1]
    norms = np.concatenate([(x[g]**2).sum(1) for g in np.array_split(ids, 100)])
    center, spread = log_cost.mean(), max(log_cost.std(), 1e-5)
    z = (log_cost-center)/spread
    rng = np.random.default_rng(seed)
    w = rng.normal(0, (2/max(1, np.mean(norms)))**.5, (dim, 32)).astype("f")
    b = np.zeros(32, "f")
    v = rng.normal(0, 32**-.5, (32, 2)).astype("f")
    c = np.zeros(2, "f")
    params = [w,b,v,c]
    moments = [[np.zeros_like(p) for p in params] for _ in range(2)]
    perm_rng = np.random.default_rng(seed)
    i = 0
    for _ in range(25):
        if any(Path(p).exists() for p in ("STOP", "PAUSE")):
            raise InterruptedError
        perm = perm_rng.permutation(n)
        for j in range(0, n, 128):
            idx = perm[j:j+128]
            a = x[ids[idx]]
            h = np.maximum(0, a @ w + b)
            out = h @ v + c
            e = np.column_stack([sigmoid(out[:,0])-y[idx], out[:,1]-z[idx]]) / len(idx)
            dh = (e @ v.T) * (h > 0)
            i += 1
            for par, m, s, grad in zip(params, *moments, [a.T @ dh, dh.sum(0), h.T @ e, e.sum(0)]):
                m *= .9
                m += .1*grad
                s *= .999
                s += .001*grad**2
                par -= .003 * (m/(1-.9**i)) / (np.sqrt(s/(1-.999**i)) + 1e-8)
    return (params, center, spread)


def sigmoid(x):
    return 1/(1+np.exp(-x.clip(-50,50)))


def scores(model, a):
    (w,b,v,c), center, spread = model
    pred = np.concatenate([np.maximum(0, a[g] @ w + b) @ v + c
                           for g in np.array_split(np.arange(a.shape[0]), 100)])
    p = sigmoid(pred[:,0])
    return p / np.exp((center + spread*pred[:,1]).clip(-30, 30)), p


def paired(mods, a, b):
    totals = defaultdict(lambda: [0.,0.])
    for m,x,y in zip(mods,a,b,strict=True):
        totals[m][0] += x
        totals[m][1] += y
    data = np.array(list(totals.values()))
    draw = np.random.default_rng(20261211).integers(len(data), size=(2000,len(data)))
    values = data[draw].sum(1)
    return [100*(1-a.sum()/b.sum()), *np.percentile(100*(1-values[:,0]/values[:,1]), [2.5,97.5])]


def evaluate(rows, *, size_study=False):
    start = time.perf_counter()
    bucket = np.array([int(hashlib.sha256(r["module"].encode()).hexdigest(), 16)%5 for r in rows])
    pre = [prefix(r) for r in rows]
    keep = np.array([not p[0] for p in pre])
    survivors = [r for r,k in zip(rows,keep) if k]
    tr, ca, te = [f[keep] for f in (bucket>=2, bucket==1, bucket==0)]
    if not min(tr.sum(), ca.sum(), te.sum()):
        raise ValueError("Empty partition")
    tags = [set(r["x"]) for r in survivors]
    vocab = {k:i for i,k in enumerate(sorted(set.union(*(s for s,b in zip(tags,tr) if b))))}
    indices = [[vocab[tag] for tag in s if tag in vocab] for s in tags]
    x = Features(indices, len(vocab))
    def scaled(a):
        return (a-a[tr].mean(0))/np.maximum(a[tr].std(0), 1e-4)
    size = scaled(np.array([[len(set(r["x"])), len(r["x"]), int(r["x"][-2][2:]),
                              int(r["x"][-1][2:])] for r in survivors], "f"))
    t = scaled(np.log1p(np.array([p[3] for p in pre if not p[0]], "f")))
    final = [r["r"][4] for r in survivors]
    y = np.array([a[0]=="ok" for a in final])
    hb = np.array([a[1] for a in final], float)
    ns = np.array([a[2] for a in final], float)
    mods = [r["module"] for r,b in zip(rows,bucket) if b==0]
    baseline = np.array([p[:3] for p,b in zip(pre,bucket) if b==0], float)
    config = {"X":x,"T":t,"F":Features(indices,len(vocab),t),"size":size}
    result = dict(test=len(mods), survivors=[int(m.sum()) for m in (tr,ca,te)],
                  exclusive=[int(y[m].sum()) for m in (tr,ca,te)],
                  underpowered=bool(y[ca].sum()<20 or y[te].sum()<30),
                  feature_s=time.perf_counter()-start, columns=["last_calls","exclusive_solved",
                  "total_solved","total_hb","total_ms","last_hb"], arms={}, costs={}, primary={})
    saved = defaultdict(list)
    def record(key, route):
        take = route[te]
        work = baseline[:,1].copy()
        work[keep[bucket==0]] += take*hb[te]
        saved[key.split("-")[0]].append(work)
        hits = int(y[te][take].sum())
        result["arms"][key] = [int(take.sum()), hits, int(baseline[:,0].sum()) + hits,
                              int(work.sum()), (baseline[:,2].sum()+ns[te][take].sum())/1e6,
                              int(hb[te][take].sum())]
    record("always", np.ones_like(y))
    record("never", np.zeros_like(y))
    if not all(result["exclusive"]):
        result["blocked"] = "No exclusive positives in at least one partition"
        return result
    if size_study:
        # Last two entries are depth and binder-count tags, not constants.
        count = np.array([2-len(r["x"]) for r in survivors])
        record("count", count >= threshold(count, ca & y))
    start = time.perf_counter()
    ids = np.flatnonzero(tr)
    index = Index(tags[i] for i in ids)
    votes = np.zeros(len(tags))
    for i in np.flatnonzero(~tr):
        near = ids[index.nearest(tags[i])]
        votes[i] = y[near].sum()/max(1,hb[near].sum())
    result["knn_s"] = time.perf_counter()-start
    record("knn", votes >= threshold(votes, ca & y))
    for seed in SEEDS:
        for name, a in config.items():
            start = time.perf_counter()
            model = train(a, ids, y[tr], np.log(np.maximum(hb[tr],1)).astype("f"), seed)
            mid = time.perf_counter()
            ratio, prob = scores(model,a)
            result["costs"][f"{name}-{seed}"] = dict(params=sum(p.size for p in model[0]),
                fit_s=mid-start, all_infer_s=time.perf_counter()-mid,
                train_matmul_flops=int(25*tr.sum()*32*(4*a.shape[1]+12)))
            cut = threshold(ratio, ca & y)
            record(f"{name}-{seed}", ratio >= cut)
            record(f"{name}prob-{seed}", prob >= threshold(prob, ca & y))
            if name=="F":
                rng = np.random.default_rng(seed)
                other = Features(indices,len(vocab),t[rng.choice(ids,len(t))])
                record(f"U-{seed}", scores(model,other)[0]>=cut)
                record(f"random-{seed}", rng.random(len(y)) < (ratio[ca]>=cut).mean())
    for b in ("X", "U", "size", "always"):
        result["primary"][b] = paired(mods, np.mean(saved["F"],0), np.mean(saved[b],0))
    if size_study:
        result["size_vs_always"] = paired(mods, np.mean(saved["size"],0), saved["always"][0])
        result["count_vs_always"] = paired(mods, saved["count"][0], saved["always"][0])
    return result


if __name__=="__main__":
    _, rows = load(sys.argv[1])
    print(json.dumps(evaluate(rows), indent=2))
