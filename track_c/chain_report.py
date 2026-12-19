"""C12. Keep vs reset under identical terminal supervision."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from count import cohort
from pairs import Index, SEEDS, Features, fixed, heldout, model, replay

CONTROLS = ("X","S","U","H","nearest","fixed","root2")


def arrays(records):
    return (np.array([[a[0]=="ok" for a in r] for r in records]),
            np.array([[a[1] for a in r] for r in records],np.int64),
            np.array([[a[2] for a in r] for r in records],np.int64))


def extra(scores,live):
    ranking = np.argsort(-scores,axis=1,kind="stable")
    a,b = ranking[:,:2].T
    return np.column_stack((a,np.where(~live & (a%7==b%7),ranking[:,2],b)))


def columns(tags):
    return sorted({int(hashlib.sha256(s.encode()).hexdigest(),16)%2048 for s in tags})


def intervals(mods,delta):
    idx = np.unique(mods,return_inverse=True)[1]
    k = idx.max()+1
    z = np.zeros((k,1+delta.shape[1]))
    np.add.at(z,idx,np.column_stack((np.ones(len(idx)),delta)))
    rng = np.random.default_rng(20261225)
    vals = rng.multinomial(k,np.full(k,1/k),size=10000)@z
    q = .025/delta.shape[1]
    limits = np.quantile(100*vals[:,1:]/vals[:,:1],[q,1-q],axis=0)
    return np.vstack([delta.mean(0)*100,limits]).T


def study(rows,complete):
    start = perf_counter()
    y,hb,ns = arrays([r["actions"] for r in rows])
    choices = [(r["k"] or r["actions"][:7])+r["actions"][:7] for r in rows]
    labels,ch,ct = arrays(choices)
    hold = np.array([heldout(r["module"]) for r in rows])
    live = np.array([r["k"] is not None for r in rows])
    assert all((r["k"] is not None)==(r["f"] is not None)==(r["actions"][7][0]=="partial") for r in rows)
    tr,te = np.flatnonzero(~hold),np.flatnonzero(hold)
    fit,query = np.flatnonzero(~hold & ~y[:,7]),np.flatnonzero(hold & ~y[:,7])
    if len(query)<2 or not len(fit):
        return {"blocked":"insufficient partition"}
    use = ~y[te,7]
    mods = [rows[i]["module"] for i in te]
    tags = [set(r["x"]) for r in rows]
    bases = [columns(t) for t in tags]
    effect = [[2048+j for j in columns(["status:"+r["actions"][7][0]]+(r["f"] or []))]
              for r in rows]
    status = [[2048+j for j in columns(["status:"+r["actions"][7][0]])] for r in rows]
    report = dict(train=len(tr),test=len(te),modules=len(set(mods)),fit=len(fit),query=len(query),
                  live=int(live[te].sum()),features_s=perf_counter()-start,
                  probe=Counter(rows[i]["actions"][7][0] for i in te),
                  residual=[Counter(rows[i]["k"][j][0] for i in query if live[i]) for j in range(7)],
                  root_union=int(y[te].any(1).sum()),keep_union=int((labels[te,:7].any(1)|y[te,7]).sum()),
                  oracle=int((labels[te].any(1)|y[te,7]).sum()),
                  columns=["solved","calls","hb","ns"],arms={},costs={})
    logs = {}
    def record(key,order):
        out = np.column_stack((y[te,7],np.ones(len(te),int),hb[te,7],ns[te,7]))
        out[use] += replay(labels[query],ch[query],ct[query],order)
        logs.setdefault(key,[]).append(out)
    for a in range(14):
        record(("K" if a<7 else "R")+str(a%7),np.full((len(query),1),a))
    order = fixed(y[tr],hb[tr],2)
    logs["root2"] = [replay(y[te],hb[te],ns[te],np.tile(order,(len(te),1)))]
    report["root_pair"] = order
    best = min(range(14),key=lambda i:(-int(labels[fit,i].sum()),int(ch[fit,i].sum()),i))
    report["training_best"] = best
    record("fixed",np.full((len(query),1),best))
    start = perf_counter()
    index = Index(tags[i] for i in fit)
    near = [labels[fit[index.nearest(tags[i])]].sum(0).argmax() for i in query]
    report["knn_s"] = perf_counter()-start
    record("nearest",np.array(near)[:,None])
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        perm = rng.permutation(query)
        shuffle = dict(zip(perm,np.roll(perm,1)))
        for name in ("X","S","F"):
            inputs = bases if name=="X" else [a+b for a,b in zip(bases,status if name=="S" else effect)]
            test = query
            if name=="F":
                donors = rng.choice(fit,len(query))
                inputs += [bases[i]+effect[j] for i,j in zip(query,donors)]
                inputs += [bases[i]+effect[shuffle[i]] for i in query]
                test = np.concatenate((query,np.arange(len(rows),len(inputs))))
            scores,cost = model(Features(inputs,4096),fit,test,labels.astype("f"),seed,"chain")
            report["costs"][f"{name}-{seed}"] = cost
            if name=="X":
                record("extra",extra(scores,live[query]))
            names = ("F","U","H") if name=="F" else (name,)
            for mode,logits in zip(names,np.split(scores,len(names))):
                record(mode,logits.argmax(1)[:,None])
    means = {k:np.mean(v,axis=0) for k,v in logs.items()}
    for key,arr in means.items():
        report["arms"][key] = dict(mean=arr.sum(0).tolist(),solved=[int(v[:,0].sum()) for v in logs[key]])
    diff = means["K3"][:,0]-means["R3"][:,0]
    dist = intervals(mods,np.column_stack([diff]+[means["F"][:,0]-means[k][:,0] for k in CONTROLS]))
    report["contrasts"] = dict(zip(("K3-R3",*CONTROLS),dist.tolist()))
    report["switches"] = [int((diff==v).sum()) for v in (1,-1)]
    strongest = max(CONTROLS,key=lambda k:(means[k][:,0].sum(),-means[k][:,2].sum()))
    report["strongest"] = strongest
    low = complete<.75 or len(set(mods))<30 or report["live"]<100
    report["underpowered"] = dict(learned=low,execution=low or sum(report["switches"])<30)
    report["execution_pass"] = bool(not report["underpowered"]["execution"] and
           dist[0,0]>=.5 and dist[0,1]>0 and means["K3"][:,2].sum()<=1.1*means["R3"][:,2].sum())
    wins = np.array(report["arms"]["F"]["solved"])>np.array(report["arms"][strongest]["solved"])
    report["learned_pass"] = bool(not low and dist[1:,0].min()>=.5 and dist[1:,1].min()>0 and
              wins.all() and means["F"][:,2].sum()<=1.1*means[strongest][:,2].sum())
    return report


if __name__=="__main__":
    _,rows,info = cohort(Path(sys.argv[1]),Path(sys.argv[2]))
    print(json.dumps(dict(collection=info,report=study(rows,info["complete"])),indent=2))
