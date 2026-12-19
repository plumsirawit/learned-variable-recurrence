"""C20. Closure and conditional work heads for at most two root calls."""
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from chain_report import columns,arrays
from count import cohort
from frontier import compare,hull,opt,sequence,tables
from pairs import Features,SEEDS,replay,stopped
from replicate import population
from route import sigmoid

N = 8
ROWS = np.arange(N)
LISTS = [(-1,-1)]+[(i,j) for i in range(N) for j in range(-1,N) if i!=j]
FIRST,SECOND = np.array(LISTS).T
OTHERS = ("I","D","S","L","B","static")


def outputs(z):
    a,b = z.reshape(-1,N,N,2).transpose(3,0,1,2)
    return sigmoid(a),np.logaddexp(b,0),b


def gradient(z,y,t,conditional):
    p,c,b = outputs(z)
    dp = p-y[:,None,:]
    dc = sigmoid(b)*(1-t[:,None,:]/np.maximum(c,1e-20))
    if conditional:
        mask = (~y[:,:,None]) | np.eye(N,dtype=bool)
        dp *= mask
        dc *= mask
    return np.stack((dp,dc),axis=-1).reshape(z.shape)/z.size


def train(x,y,cost,arm,seed):
    tic = perf_counter()
    n,d = len(y),x.shape[1]
    rng = np.random.default_rng(seed)
    scale = (2/max(1,np.mean([len(k) for k in x.indices[:n]])))**.5
    out = 2*N*N
    hdim = out if arm=="L" else 32
    w = rng.normal(0,scale,(d,hdim)).astype("f")
    b = np.zeros(hdim,"f")
    params = [w,b]
    flops = 4*d*hdim
    infer = 2*d*hdim
    if arm!="L":
        v = rng.normal(0,hdim**-.5,(hdim,out)).astype("f")
        e = np.zeros(out,"f")
        params.extend((v,e))
        flops += 6*hdim*out
        infer += 2*hdim*out
    moments = [[np.zeros_like(p) for p in params] for _ in range(2)]
    center = cost.mean(0)
    t = (cost/center).astype("f")
    step = 0
    for _ in range(25):
        if stopped():
            raise InterruptedError
        order = rng.permutation(n)
        for i in range(0,n,128):
            r = order[i:i+128]
            a = x[r]
            h = a@w+b
            if arm!="L":
                h = np.maximum(h,0)
            z = h if arm=="L" else h@v+e
            err = gradient(z,y[r],t[r],arm!="I")
            dh = err if arm=="L" else (err@v.T)*(h>0)
            grads = [a.T@dh,dh.sum(0)]
            if arm!="L":
                grads.extend((h.T@err,err.sum(0)))
            step += 1
            for param,m,s,g in zip(params,*moments,grads):
                m *= .9
                m += .1*g
                s *= .999
                s += .001*g*g
                param -= .003*(m/(1-.9**step))/(np.sqrt(s/(1-.999**step))+1e-8)
    mid = perf_counter()
    scores = []
    for j in range(n,x.shape[0],256):
        h = x[np.arange(j,min(j+256,x.shape[0]))]@w+b
        scores.append(h if arm=="L" else np.maximum(h,0)@v+e)
    p,c,_ = outputs(np.vstack(scores))
    c = c*center
    assert np.isfinite(p).all() and np.isfinite(c).all()
    return p,c,dict(train_s=mid-tic,infer_s=perf_counter()-mid,params=sum(p.size for p in params),
                    train_matmul_flops=25*n*flops,infer_matmul_per_goal=infer)


def choose(p,c,price,variant):
    value = p-price*c
    d = value[:,ROWS,ROWS]
    q = np.zeros((len(p),len(LISTS)))
    # Sentinel -1 is masked on both the stop and singleton alternatives.
    q[:,1:] = d[:,FIRST[1:]]
    j = SECOND>=0
    if variant=="S":
        q[:,j] = -np.inf
    else:
        follow = d[:,SECOND[j]] if variant=="D" else value[:,FIRST[j],SECOND[j]]
        q[:,j] += (1-p[:,FIRST[j],FIRST[j]])*follow
    return q.argmax(1)


def play(data,ids):
    y,h,t = [np.column_stack((x,np.zeros(len(x),x.dtype))) for x in data]
    result = replay(y,h,t,np.array(LISTS)[ids])
    result[:,1] = (FIRST[ids]>=0).astype(int)+((SECOND[ids]>=0)&~y[np.arange(len(y)),FIRST[ids]])
    return result


def bins(rows):
    return np.searchsorted([10,20,40,80],[len(r["x"])-2 for r in rows])


def bin_policy(data,group,price):
    table = []
    for i in range(len(LISTS)):
        out = play(data,np.full(len(group),i))
        u = out[:,0]-price*out[:,2]
        table.append(np.bincount(group,u,minlength=5))
    sums = np.array(table)
    return np.where(np.bincount(group,minlength=5)>0,sums.argmax(0),sums.sum(1).argmax())


def static(data,idx):
    x,y,last = opt(tables(data[0],data[idx],np.zeros(len(data[0]))))
    return x[0],y[0],last[0],hull(x[0],y[0])


def intervals(data,mods,arms,price):
    tab = tables(data[0],data[1],mods)
    keys,ids = np.unique(mods,return_inverse=True)
    m = len(keys)
    utility = {k:a[:,:,0]-price*a[:,:,2] for k,a in arms.items()}
    sums = np.zeros((m,len(arms)+1))
    np.add.at(sums,ids,np.column_stack([np.ones(len(mods))]+[utility[k].mean(0) for k in ("C",*OTHERS[:-1])]))
    rng = np.random.default_rng(20270104)
    sims = []
    for _ in range(20):
        if stopped():
            raise InterruptedError
        w = rng.multinomial(m,np.full(m,1/m),size=100).astype(float)
        vals = w@sums
        cost,hit,_ = opt((w@tab.reshape(m,-1)).reshape(100,*tab.shape[1:]))
        best = (hit-price*cost).max(1)
        sims.append(100*(vals[:,1:2]-np.column_stack((vals[:,2:],best)))/vals[:,:1])
    costs,hits,_ = opt(tab.sum(0,keepdims=True))
    values = {k:u.sum(1) for k,u in utility.items()}
    values["static"] = (hits-price*costs).max()
    q = .025/len(OTHERS)
    lo,hi = np.quantile(np.vstack(sims),[q,1-q],axis=0)
    results = {}
    for k,l,h in zip(OTHERS,lo,hi):
        diff = 100*(values["C"]-values[k])/len(mods)
        results[k] = dict(mean=float(diff.mean()),lo=float(l),hi=float(h),seeds=diff.tolist(),
                         passed=bool(diff.min()>0 and diff.mean()>=.2 and l>0))
    return results


def study(tr,te):
    a,b = [arrays([r["actions"] for r in rows]) for rows in (tr,te)]
    price = .5*a[0][:,6].sum()/a[1][:,6].sum()
    tic = perf_counter()
    x = Features([columns(r["x"]) for r in tr+te],2048)
    prep = perf_counter()-tic
    models = {k:[train(x,a[0],a[1],k,s) for s in SEEDS] for k in ("C","I","L")}
    models["D"] = models["S"] = models["C"]
    base,time = static(b,1),static(b,2)
    report = dict(training=len(tr),test=len(te),feature_s=prep,
           costs={k:[r[2] for r in models[k]] for k in ("C","I","L")},columns=["solved","calls","hb","ns"])
    for multiple in (.5,1.,2.):
        lam = multiple*price
        scores = {}
        overhead = {}
        policies = {}
        for k,values in models.items():
            preds = []
            overhead[k] = prep+np.mean([v[2]["infer_s"] for v in values])
            for p,c,_ in values:
                tic = perf_counter()
                ids = choose(p,c,lam,k)
                overhead[k] += (perf_counter()-tic)/3
                preds.append(ids)
            policies[k] = preds
            scores[k] = np.stack([play(b,ids) for ids in preds])
        rules = bin_policy(a,bins(tr),lam)
        tic = perf_counter()
        policies["B"] = [rules[bins(te)]]
        overhead["B"] = perf_counter()-tic
        scores["B"] = play(b,policies["B"][0])[None]
        h,z,last,chain = base
        best = int((z-lam*h).argmax())
        point = dict(price=lam,static_order=sequence(last,best),static_work=float(h[best]),
                     static_solved=float(z[best]),static_utility=float(z[best]-lam*h[best]),
                     bins=[LISTS[i] for i in rules],arms={})
        for k,runs in scores.items():
            y,calls,cost,ns = runs.sum(1).mean(0)
            hbsolved = compare(h,z,chain,cost)[0]
            tsolved = compare(time[0],time[1],time[3],ns+overhead[k]*1e9)[0]
            choices = np.concatenate(policies[k])
            first = np.bincount(FIRST[choices]+1,minlength=9)/len(choices)
            point["arms"][k] = dict(mean=[y,calls,cost,ns],utility=y-lam*cost,first=first.tolist(),
                        overhead_s=overhead[k],hb_gap=y-hbsolved,time_gap=y-tsolved)
        report[str(multiple)] = point
        if multiple==1:
            report["contrasts"] = intervals(b,[r["module"] for r in te],scores,lam)
            c = point["arms"]["C"]
            report["passed"] = bool(all(v["passed"] for v in report["contrasts"].values()) and
                                    c["hb_gap"]>0 and c["time_gap"]>0)
    return report


if __name__=="__main__":
    old,prior,fresh = (Path(s) for s in sys.argv[1:])
    _,tr,_ = cohort(old,prior)
    info,te = population(old,prior,fresh)
    assert len(tr)==22315 and len(te)==22549
    print(json.dumps(dict(manifest=info["manifest"],**study(tr,te)),indent=2))
