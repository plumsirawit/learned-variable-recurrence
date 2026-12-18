"""C15. Two ways of estimating a conditional ratio and a paired file AUC test."""
from pathlib import Path
import json
import sys
from time import perf_counter

import numpy as np

from chain_report import arrays, columns
from count import cohort
from frontier import tables, opt, hull, compare, sequence
from pairs import Features, Index, replay, stopped, SEEDS
from replicate import population
from route import sigmoid

BUDGETS = np.array([.25,.5,.75])


def gradient(out,u,v,mode):
    if mode=="E":
        a = np.column_stack((u,v))
        return ((1+a)*sigmoid(out)-a)/2
    assert mode in ("P","D","L")
    d = (u+(1 if mode=="P" else v))*sigmoid(out[:,0]-out[:,1])-u
    return np.column_stack((d,-d))


def net(x,uv,seed,mode):
    start = perf_counter()
    n,d = len(uv),x.shape[1]
    rng = np.random.default_rng(seed)
    scale = (2/max(1,np.mean([len(r) for r in x.indices[:n]])))**.5
    if mode=="L":
        w,b = rng.normal(0,scale,(d,2)).astype("f"),np.zeros(2,"f")
        params = [w,b]
        train,apply = 4*d*2,2*d*2
    else:
        w,b = rng.normal(0,scale,(d,32)).astype("f"),np.zeros(32,"f")
        v,c = rng.normal(0,32**-.5,(32,2)).astype("f"),np.zeros(2,"f")
        params = [w,b,v,c]
        train,apply = 32*(4*d+6*2),2*32*(d+2)
    moments = [[np.zeros_like(p) for p in params] for _ in range(2)]
    step = 0
    for _ in range(25):
        if stopped():
            raise InterruptedError
        order = rng.permutation(n)
        for i in range(0,n,128):
            ix = order[i:i+128]
            a = x[ix]
            h = a@w+b
            if mode!="L":
                h = np.maximum(0,h)
            z = h if mode=="L" else h@v+c
            err = gradient(z,*uv[ix].T,mode)/len(ix)
            dh = err if mode=="L" else (err@v.T)*(h>0)
            grads = [a.T@dh,dh.sum(0)]
            if mode!="L":
                grads.extend((h.T@err,err.sum(0)))
            step += 1
            for p,m,s,g in zip(params,*moments,grads):
                m *= .9
                m += .1*g
                s *= .999
                s += .001*g*g
                p -= .003*(m/(1-.9**step))/(np.sqrt(s/(1-.999**step))+1e-8)
    mid = perf_counter()
    scores = []
    for ids in np.array_split(np.arange(n,x.shape[0]),1+(x.shape[0]-n)//256):
        z = x[ids]@w+b
        if mode!="L":
            z = np.maximum(0,z)@v+c
        scores.append(z[:,0]-z[:,1])
    return np.concatenate(scores),dict(train_s=mid-start,infer_s=perf_counter()-mid,
                    params=sum(p.size for p in params),train_matmul_flops=25*n*train,
                    inference_matmul_flops_per_goal=apply)


def samples(rows):
    y,hb,ns = arrays([r["actions"] for r in rows])
    early = replay(y,hb,ns,np.tile([0,3],(len(rows),1)))
    keep = early[:,0]==0
    chosen = [r for r,k in zip(rows,keep) if k]
    mods,ids = np.unique([r["module"] for r in rows],return_inverse=True)
    return chosen,np.column_stack((y[keep,6],hb[keep,6],ns[keep,6])),early.sum(0),ids[keep],len(mods)


def area(score,out,ids,m,weights):
    """Exact weighted pair sums with a half credit for every tied pair."""
    assert np.isfinite(score).all()
    ix = np.argsort(-score,kind="stable")
    y,h,t = out[ix].T
    files = ids[ix]
    scores = score[ix]
    starts = np.r_[0,1+np.flatnonzero(scores[:-1]!=scores[1:])]
    yy,hh,tt = [np.add.reduceat(a,starts) for a in (y,h,t)]
    assert min(hh)>0
    xs = np.r_[0,hh.cumsum()]
    grid = BUDGETS*xs[-1]
    solved = np.interp(grid,xs,np.r_[0,yy.cumsum()])
    elapsed = np.interp(grid,xs,np.r_[0,tt.cumsum()])/1e9
    # pair[i,j] holds work ranked below each success in i and belonging to j.
    pair = np.zeros((m,m))
    for i in np.flatnonzero(y):
        left,right = np.searchsorted(-scores,-scores[i],side="left"),np.searchsorted(-scores,-scores[i],side="right")
        pair[files[i]] += np.bincount(files[left:],h[left:],minlength=m)
        pair[files[i]] -= .5*np.bincount(files[left:right],h[left:right],minlength=m)
    denom = (weights@np.bincount(files,y,minlength=m))*(weights@np.bincount(files,h,minlength=m))
    active = np.unique(files[y>0])
    num = ((weights@pair[active].T)*weights[:,active]).sum(1)
    assert (denom>0).all()
    value = float(pair.sum()/(float(y.sum())*h.sum()))
    assert np.isclose(value,((hh*(yy.cumsum()-.5*yy)).sum()/float(y.sum()))/h.sum())
    return dict(area=value,extra=solved.tolist(),additional_s=elapsed.tolist()),num/denom


def envelope(rows,budgets):
    y,hb,_ = arrays([r["actions"] for r in rows])
    c,s,last = opt(tables(y,hb,np.zeros(len(y))))
    chain = hull(c[0],s[0])
    result = []
    for b in budgets:
        val,l,r,p = compare(c[0],s[0],chain,b)
        result.append(dict(work=float(b),solved=val,left=sequence(last[0],l),
                           right=sequence(last[0],r),right_weight=p))
    return result


def rankers(train,test,uv):
    start = perf_counter()
    x = Features([columns(r["x"]) for r in train+test],2048)
    prep = perf_counter()-start
    for name in ("D","E","P","L"):
        for seed in SEEDS:
            score,stats = net(x,uv,seed,name)
            yield name,score,dict(seed=seed,features_s=prep,**stats)
    start = perf_counter()
    index = Index([set(r["x"]) for r in train])
    pred = []
    for i,r in enumerate(test):
        if i%200==0 and stopped():
            raise InterruptedError
        a,b = uv[index.nearest(set(r["x"]))].sum(0)
        pred.append((1+a)/(1+b))
    yield "knn",np.array(pred),dict(index_and_query_s=perf_counter()-start)
    for name,key in [("count",lambda r:len(r["x"])-2),("time",lambda r:r["actions"][3][1]),
                     ("random",lambda r:0)]:
        start = perf_counter()
        score = -np.array([key(r) for r in test])
        yield name,score,dict(infer_s=perf_counter()-start)


def study(train_rows,test_rows,complete):
    tr,labels,_,_,_ = samples(train_rows)
    te,out,base,ids,m = samples(test_rows)
    info = dict(n_train=len(tr),n_test=len(te),train_pos=int(labels[:,0].sum()),test_pos=int(out[:,0].sum()),
                modules=m,test_starts=len(test_rows),early_columns=["solved","calls","hb","ns"],
                early=base.tolist(),final=out.sum(0).tolist(),budget_fraction=BUDGETS.tolist())
    if min(info["train_pos"],info["test_pos"])<100 or m<30 or complete<.75:
        return dict(**info,underpowered=True,passed=False)
    uv = (labels[:,:2]/labels[:,:2].mean(0)).astype("f")
    static = envelope(test_rows,base[2]+BUDGETS*out[:,1].sum())
    rng = np.random.default_rng(20261228)
    weights = rng.multinomial(m,np.full(m,1/m),size=5000).astype(float)
    res,sims = {},{}
    for name,score,cost in rankers(tr,te,uv):
        start = perf_counter()
        np.argsort(-score,kind="stable")
        cost["sort_s"] = perf_counter()-start
        stats,boot = area(score,out,ids,m,weights)
        res.setdefault(name,[]).append(dict(**stats,**cost))
        sims.setdefault(name,[]).append(boot)
    aa = {k:np.array([s["area"] for s in v]) for k,v in res.items()}
    gaps = {}
    q = .025/(len(aa)-1)
    for k,x in aa.items():
        if k=="D":
            continue
        d = aa["D"]-x
        boot = np.mean(sims["D"],0)-np.mean(sims[k],0)
        lo,hi = np.quantile(boot,[q,1-q])
        gaps[k] = dict(mean=float(d.mean()),seeds=d.tolist(),lo=float(lo),hi=float(hi),
                       passed=bool(d.mean()>=.02 and d.min()>0 and lo>0))
    d_static = base[0]+np.mean([s["extra"] for s in res["D"]],0)-[s["solved"] for s in static]
    passed = d_static[1]>0 and all(s["passed"] for s in gaps.values())
    return dict(**info,underpowered=False,results=res,static=static,d_static=d_static.tolist(),
                gaps=gaps,passed=bool(passed))


if __name__=="__main__":
    old,prior,fresh = (Path(s) for s in sys.argv[1:])
    _,train,_ = cohort(old,prior)
    info,test = population(old,prior,fresh)
    result = study(train,test,info["complete"])
    print(json.dumps(dict(manifest=info["manifest"],**result),indent=2))
