"""C09. Offline proof coverage with at most two calls. No hyperparameter selection."""
from collections import Counter
import hashlib
from itertools import combinations,permutations
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from analyze import Index, SEEDS, heldout, load
from prefix import stopped
from prefix_report import load as prefix_data
from route import Features, sigmoid

PAIRS = np.array(list(combinations(range(8),2)))
LEFT,RIGHT = PAIRS.T
CONTROLS = ("fixed2","own","I","greedy","exact")
DIM = 2048


def target(y,mode):
    x1,x2 = y[:,LEFT],y[:,RIGHT]
    aux = np.maximum(x1,x2) if mode=="J" else (x1+x2)/2
    return np.column_stack([y,aux])


def model(x,tr,te,y,seed,mode):
    start = perf_counter()
    rng = np.random.default_rng(seed)
    # Same initial values and same stream of batches for both targets.
    labels = y[tr] if mode=="chain" else target(y[tr],mode)
    outputs = labels.shape[1]
    n = len(tr)
    mean = np.mean([len(x.indices[i]) for i in tr])
    w = rng.normal(0,(2/max(1,mean))**.5,(x.shape[1],32)).astype("f")
    b = np.zeros(32,"f")
    v = rng.normal(0,32**-.5,(32,outputs)).astype("f")
    c = np.zeros(outputs,"f")
    pars = (w,b,v,c)
    ms,vs = [[np.zeros_like(p) for p in pars] for _ in range(2)]
    step = 0
    for _ in range(25):
        if stopped():
            raise InterruptedError
        order = rng.permutation(n)
        for j in range(0,n,128):
            ids = order[j:j+128]
            a = x[tr[ids]]
            h = np.maximum(0,a@w+b)
            err = (sigmoid(h@v+c)-labels[ids])/(len(ids)*outputs)
            dh = (err@v.T)*(h>0)
            step += 1
            for p,m,s,g in zip(pars,ms,vs,(a.T@dh,dh.sum(0),h.T@err,err.sum(0))):
                m *= .9
                m += .1*g
                s *= .999
                s += .001*g*g
                p -= .003*(m/(1-.9**step))/(np.sqrt(s/(1-.999**step))+1e-8)
    mid = perf_counter()
    logits = np.vstack([np.maximum(0,x[te[j:j+256]]@w+b)@v+c for j in range(0,len(te),256)])
    assert np.isfinite(logits).all()
    cost = dict(train_s=mid-start,infer_s=perf_counter()-mid,params=sum(p.size for p in pars),
                train_matmul_flops=25*n*32*(4*x.shape[1]+6*outputs),
                inference_matmul_flops_per_goal=2*32*(x.shape[1]+outputs))
    return logits,cost


def fixed(y,hb,b):
    def key(seq):
        live = np.ones(len(y),bool)
        work = 0
        for a in seq:
            work += hb[live,a].sum()
            live &= ~y[:,a]
        return live.sum(),work,seq
    return min(permutations(range(y.shape[1]),b),key=key)


def choose_pairs(scores):
    pair = PAIRS[scores[:,8:].argmax(1)].copy()
    marginal = np.take_along_axis(scores,pair,axis=1)
    flip = marginal[:,1]>marginal[:,0]
    pair[flip] = pair[flip,::-1]
    return pair


def neighbours(y):
    hits = y.sum(0)
    a = hits.argmax()
    gain = y[~y[:,a]].sum(0)
    gain[a] = -1
    first,second = PAIRS[(y[:,LEFT]|y[:,RIGHT]).sum(0).argmax()]
    if hits[second]>hits[first]:
        first,second = second,first
    return (a,gain.argmax()),(first,second)


def replay(y,hb,ns,order):
    n = len(y)
    alive = np.ones(n,bool)
    rows = np.arange(n)
    cost = np.zeros((n,4),np.int64)
    for a in order.T:
        cost[:,1] += alive
        cost[:,2] += alive*hb[rows,a]
        cost[:,3] += alive*ns[rows,a]
        alive &= ~y[rows,a]
    cost[:,0] = ~alive
    return cost


def contrasts(mods,diff):
    keys,ids = np.unique(mods,return_inverse=True)
    sums = np.zeros((len(keys),diff.shape[1]+1))
    np.add.at(sums,ids,np.column_stack([np.ones(len(ids)),diff]))
    rng = np.random.default_rng(20261223)
    draws = []
    for _ in range(100):
        r = sums[rng.integers(len(keys),size=(100,len(keys)))].sum(1)
        draws.append(100*r[:,1:]/r[:,:1])
    q = .025/diff.shape[1]
    ci = np.quantile(np.vstack(draws),[q,1-q],axis=0)
    return np.vstack([100*diff.mean(0),ci]).T


def study(rows,complete):
    te = np.array([i for i,r in enumerate(rows) if heldout(r["module"])])
    tr = np.array([i for i,r in enumerate(rows) if not heldout(r["module"])])
    if not len(tr) or not len(te):
        return {"blocked":"empty split"}
    modules = [rows[i]["module"] for i in te]
    actions = [r["actions"] for r in rows]
    y = np.array([[a[0]=="ok" for a in row] for row in actions])
    hb = np.array([[a[1] for a in row] for row in actions],np.int64)
    ns = np.array([[a[2] for a in row] for row in actions],np.int64)
    assert y.shape==(len(rows),8)
    exhaustive = int(y[te].any(1).sum())
    report = dict(train=len(tr),test=len(te),modules=len(set(modules)),complete=complete,
                  exhaustive=exhaustive,columns=["solved","calls","heartbeat","ns"],
                  fixed={},models={},results={})
    logs = {}
    def record(name,order):
        assert len(order)==len(te) and (np.diff(np.sort(order,1),axis=1)>0).all()
        result = replay(y[te],hb[te],ns[te],order)
        logs.setdefault(name,[]).append(result)
    start = perf_counter()
    for b in (1,2,3):
        seq = fixed(y[tr],hb[tr],b)
        report["fixed"][b] = seq
        record("fixed"+str(b),np.tile(seq,(len(te),1)))
    report["fixed_fit_s"] = perf_counter()-start
    start = perf_counter()
    tags = [set(r["x"]) for r in rows]
    index = Index(tags[i] for i in tr)
    knn = []
    for j,i in enumerate(te):
        if j%100==0 and stopped():
            raise InterruptedError
        knn.append(neighbours(y[tr[index.nearest(tags[i])]]))
    report["knn_s"] = perf_counter()-start
    record("greedy",np.array(knn)[:,0])
    record("exact",np.array(knn)[:,1])
    start = perf_counter()
    mapping = {s:int(hashlib.sha256(s.encode()).hexdigest(),16)%DIM for group in tags for s in group}
    x = Features([sorted({mapping[s] for s in group}) for group in tags],DIM)
    report["feature_s"] = perf_counter()-start
    for seed in SEEDS:
        for mode in ("I","J"):
            logits,cost = model(x,tr,te,y.astype("f"),seed,mode)
            start = perf_counter()
            top = np.argsort(-logits[:,:8],axis=1,kind="stable")
            pair = choose_pairs(logits) if mode=="J" else top[:,:2]
            cost["choice_s"] = perf_counter()-start
            report["models"][f"{mode}-{seed}"] = cost
            record(mode,pair)
            if mode=="J":
                record("own",top[:,:2])
            else:
                record("I1",top[:,:1])
                record("I3",top[:,:3])
    means = {}
    for name,arms in logs.items():
        means[name] = np.mean(arms,axis=0)
        report["results"][name] = dict(mean=means[name].sum(0).tolist(),
                                        solved=[int(r[:,0].sum()) for r in arms])
        assert max(report["results"][name]["solved"])<=exhaustive
    best = max(CONTROLS,key=lambda a:(means[a][:,0].sum(),-means[a][:,2].sum()))
    diff = np.column_stack([means["J"][:,0]-means[a][:,0] for a in CONTROLS])
    ci = contrasts(modules,diff)
    report["best"] = best
    report["contrasts"] = dict(zip(CONTROLS,ci.round(5).tolist()))
    report["headroom_pp"] = 100*(exhaustive-means["fixed2"][:,0].sum())/len(te)
    report["cost_ratio"] = means["J"][:,2].sum()/max(1,means[best][:,2].sum())
    wins = np.array(report["results"]["J"]["solved"])>np.array(report["results"][best]["solved"])
    report["underpowered"] = report["modules"]<30 or complete<.75
    report["passed"] = bool(not report["underpowered"] and ci[:,0].min()>=1 and ci[:,1].min()>0
                            and wins.all() and report["cost_ratio"]<=1.1)
    return report


def main(mode,path):
    if mode=="source":
        _,rows = load(path)
        for r in rows:
            r["actions"] = r["r"]+[r["p"]]
        return study(rows,1.)
    assert mode=="mathlib"
    info,rows = prefix_data(Path(path))
    for r in rows:
        acts = r["actions"]
        r["actions"] = acts[:4]+[acts[8]]+acts[5:8]
    return study(rows,info["complete"])


if __name__=="__main__":
    print(json.dumps(main(*sys.argv[1:]),indent=2))
