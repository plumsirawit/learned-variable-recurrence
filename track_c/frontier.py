"""C11. Exact coverage envelope over randomized fixed lists, including immediate stop."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from pairs import (DIM, Features, SEEDS, choose_pairs, heldout, load, model, prefix_data,
                   replay, stopped)


def tables(y,cost,modules):
    """Aggregate cost by module, failed subset and action, plus success counts."""
    n = y.shape[1]
    count = 1<<n
    ids = np.unique(modules,return_inverse=True)[1]
    a = np.zeros((ids.max()+1,count,n+1))
    np.add.at(a,(ids,y.astype(int)@(1<<np.arange(n))),np.column_stack((cost,np.ones(len(ids)))))
    for k in range(n):
        step = 1<<k
        v = a.reshape(len(a),-1,2,step,n+1)
        v[:,:,1] += v[:,:,0]
    # A row survived subset S iff its success mask lies inside the complement.
    return np.ascontiguousarray(a[:,::-1])


def opt(tab):
    """Return support points and predecessor actions for each bootstrap replica."""
    batch,count,d = tab.shape
    n = d-1
    costs = np.zeros((batch,count))
    last = np.zeros((batch,count),np.int8)
    hits = tab[:,0,-1:]-tab[:,:,-1]
    for s in range(1,count):
        actions = np.array([i for i in range(n) if s & (1<<i)])
        prev = s^(1<<actions)
        cand = costs[:,prev]+tab[:,prev,actions]
        last[:,s] = actions[cand.argmin(1)]
        costs[:,s] = cand.min(1)
    return costs,hits,last


def sequence(last,s):
    out = []
    while s:
        a = int(last[s])
        out.append(a)
        s ^= 1<<a
    return out[::-1]


def hull(x,y):
    # At equal cost keep the highest coverage. Drop dominated or collinear points.
    out = []
    for s in np.lexsort((-y,x)):
        if out and y[s]<=y[out[-1]]:
            continue
        while len(out)>=2:
            i,j = out[-2:]
            if (y[j]-y[i])*(x[s]-x[j])>(y[s]-y[j])*(x[j]-x[i]):
                break
            out.pop()
        out.append(int(s))
    return out


def compare(costs,hits,chain,budget):
    x = costs[chain]
    j = min(int(np.searchsorted(x,budget,side="left")),len(x)-1)
    i = max(0,j-1)
    left,right = chain[i],chain[j]
    f = min(1.,(budget-x[i])/(x[j]-x[i])) if j>0 else 0.
    return float((1-f)*hits[left]+f*hits[right]),left,right,float(f)


def observed(tab,arms,idx,overhead):
    c,h,last = opt(tab.sum(0,keepdims=True))
    x,y = c[0],h[0]
    chain = hull(x,y)
    points = [dict(order=sequence(last[0],s),work=int(x[s]),solved=int(y[s])) for s in chain]
    comparisons = {}
    for name,arr in arms.items():
        work = arr[:,:,idx].sum(1)
        solved = arr[:,:,0].sum(1)
        mean_cost = float(work.mean()+overhead[name])
        base,l,r,f = compare(x,y,chain,mean_cost)
        delta = [(v-compare(x,y,chain,k+overhead[name])[0])*100/arr.shape[1] for k,v in zip(work,solved)]
        comparisons[name] = dict(cost=mean_cost,solved=float(solved.mean()),static=base,
                gap_pp=100*(solved.mean()-base)/arr.shape[1],seed_gaps_pp=delta,
                left=sequence(last[0],l),right=sequence(last[0],r),right_weight=f)
    return dict(envelope=points,comparison=comparisons)


def interval(tab,arm,modules):
    ids = np.unique(modules,return_inverse=True)[1]
    actual = np.zeros((len(tab),3))
    np.add.at(actual,ids,arm[:,:,[0,2,1]].mean(0))
    # I1 is executed once per example. The final column equals module size.
    assert actual[:,2].sum()==len(modules)
    rng = np.random.default_rng(20261224)
    dist = []
    for _ in range(20):
        if stopped():
            raise InterruptedError
        weights = rng.multinomial(len(tab),np.full(len(tab),1/len(tab)),size=100).astype(float)
        vals = weights@actual
        sample = (weights@tab.reshape(len(tab),-1)).reshape(100,*tab.shape[1:])
        costs,hits,_ = opt(sample)
        for x,y,(solved,budget,size) in zip(costs,hits,vals):
            base = compare(x,y,hull(x,y),budget)[0]
            dist.append(100*(solved-base)/size)
    return np.percentile(dist,[2.5,97.5]).tolist()


def regenerate(rows,ref):
    tr = np.array([i for i,r in enumerate(rows) if not heldout(r["module"])])
    te = np.array([i for i,r in enumerate(rows) if heldout(r["module"])])
    modules = [rows[i]["module"] for i in te]
    assert (len(tr),len(te),len(set(modules)))==(ref["train"],ref["test"],ref["modules"])
    a = [r["actions"] for r in rows]
    y = np.array([[c[0]=="ok" for c in r] for r in a])
    hb,ns = [np.array([[c[i] for c in r] for r in a],np.int64)[te] for i in (1,2)]
    tags = [set(r["x"]) for r in rows]
    mapping = {s:int(hashlib.sha256(s.encode()).hexdigest(),16)%DIM for group in tags for s in group}
    x = Features([sorted({mapping[s] for s in group}) for group in tags],DIM)
    outs = {name:[] for name in ("I1","I","I3","J","own")}
    for seed in SEEDS:
        for mode in ("I","J"):
            logits,_ = model(x,tr,te,y.astype("f"),seed,mode)
            top = np.argsort(-logits[:,:8],axis=1,kind="stable")
            choices = ({"I1":top[:,:1],"I":top[:,:2],"I3":top[:,:3]} if mode=="I" else
                       {"own":top[:,:2],"J":choose_pairs(logits)})
            for name,order in choices.items():
                outs[name].append(replay(y[te],hb,ns,order))
    arms = {k:np.array(z) for k,z in outs.items()}
    checks = {}
    for name,arr in arms.items():
        gold = ref["results"][name]
        checks[name] = dict(replay=arr[:,:,0].sum(1).tolist(),reference=gold["solved"],
                             same_totals=bool(np.allclose(arr.sum(1).mean(0),gold["mean"],rtol=0,atol=.01)))
    return modules,y[te],hb,ns,arms,checks


def run(mode,path,reference):
    ref = json.loads(Path(reference).read_text())
    if "blocked" in ref:
        return ref
    if mode=="source":
        _,rows = load(path)
        for r in rows:
            r["actions"] = r["r"]+[r["p"]]
    else:
        assert mode=="mathlib"
        _,rows = prefix_data(Path(path))
        for r in rows:
            a = r["actions"]
            r["actions"] = a[:4]+[a[8]]+a[5:8]
    modules,y,hb,ns,arms,checks = regenerate(rows,ref)
    overhead = {}
    for name in arms:
        mode1 = "I" if name.startswith("I") else "J"
        costs = [ref["models"][f"{mode1}-{seed}"] for seed in SEEDS]
        overhead[name] = 1e9*(ref["feature_s"]+np.mean([r["infer_s"]+r["choice_s"] for r in costs]))
    tab = tables(y,hb,modules)
    hrs = observed(tab,arms,2,dict.fromkeys(arms,0))
    time = observed(tables(y,ns,modules),arms,3,overhead)
    ci = interval(tab,arms["I1"],modules)
    p = hrs["comparison"]["I1"]
    matches = all(v["replay"]==v["reference"] and v["same_totals"] for v in checks.values())
    passes = p["gap_pp"]>=1 and min(p["seed_gaps_pp"])>0 and ci[0]>0 and time["comparison"]["I1"]["gap_pp"]>0
    return dict(test=len(y),modules=ref["modules"],underpowered=ref["underpowered"],checks=checks,
                matches=matches,heartbeat=hrs,ns=time,overhead_ns=overhead,ci95_pp=ci,
                passed=bool(matches and not ref["underpowered"] and passes))


if __name__=="__main__":
    print(json.dumps(run(*sys.argv[1:]),indent=2))
