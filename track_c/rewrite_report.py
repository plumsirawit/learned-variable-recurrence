"""C17. Compare post-rewrite variable correspondence on a fixed, unordered premise slate."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from pairs import SEEDS,Features,model
from prefix import sha,training


def read(folder):
    manifest = (folder/"manifest.json").read_text()
    files = json.loads(manifest)[4:]
    seen = set()
    data = []
    status = Counter()
    counts = Counter()
    for rel,n,digest in sorted(files):
        info = json.loads((folder/(sha(rel)+".json")).read_text())
        assert training(rel) and (info["file"],info["source"],info["planned"])==(rel,digest,n)
        status[info["status"]] += 1
        counts["planned"] += n
        assert len(info["rows"])==(n if info["status"]=="ok" else 0)
        for r in sorted(info["rows"],key=lambda a:a["line"]):
            if r["root"] is None:
                counts["other"] += 1
            elif r["type"] in seen:
                counts["duplicates"] += 1
            else:
                seen.add(r["type"])
                r["module"] = rel
                data.append(r)
    return data,dict(manifest=sha(manifest),files=status,complete=status["ok"]/len(files),
                     retained=len(data),**counts)


def edit(a,b):
    # Myers bit-vector Levenshtein distance. Python integers supply the required bits.
    if not a:
        return len(b)
    positions = defaultdict(int)
    for i,s in enumerate(a):
        positions[s] |= 1<<i
    p,m,dist,top = -1,0,len(a),1<<(len(a)-1)
    for x in b:
        eq = positions[x]
        v = eq | m
        z = (((eq&p)+p)^p)|eq
        hp,hm = m | ~(z|p),p&z
        dist += int(bool(hp&top))-int(bool(hm&top))
        hp,hm = (hp<<1)|1,hm<<1
        p,m = hm | ~(v|hp),hp&v
    return dist


def sides(state,arm):
    a,b = state
    ids = sorted({x for x in a+b if x.startswith("v")})
    if arm=="M":
        return tuple(["v" if s.startswith("v") else s for s in seq] for seq in (a,b))
    if arm=="S":
        repl = dict(zip(ids,ids[1:]+ids[:1]))
        return a,[repl.get(x,x) for x in b]
    assert arm=="E"
    return a,b


def match(a,b):
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))


def features(state,arm):
    if state is None:
        return [0.]*32
    a,b = sides(state,arm)
    n = max(len(a),len(b),1)
    def overlap(x,y):
        return sum((Counter(x)&Counter(y)).values())/n
    def bins(x,y):
        pos = defaultdict(list)
        for i,tok in enumerate(y):
            pos[tok].append(i)
        count = Counter()
        out = [0.]*10
        for i,tok in enumerate(x):
            k = count[tok]
            count[tok] += 1
            j = 0 if k>=len(pos[tok]) else 5+max(-4,min(4,pos[tok][k]-i))
            out[j] += 1/max(len(x),1)
        return out
    return [1.,len(a)/384,len(b)/384,abs(len(a)-len(b))/n,
            sum(s.startswith("v") for s in a)/n,sum(s.startswith("v") for s in b)/n,
            match(a,b)/n,match(a[::-1],b[::-1])/n,sum(x==y for x,y in zip(a,b))/n,
            overlap(a,b),overlap(list(zip(a,a[1:])),list(zip(b,b[1:]))),float(n>=384)]+bins(a,b)+bins(b,a)


def cost(records):
    hb = ns = 0
    for j,(status,h,t) in enumerate(records,1):
        hb += h
        ns += t
        if status=="ok":
            return 1,j,hb,ns
    return 0,len(records),hb,ns


def layout(rows):
    states,branch,first,groups,base = [],[],[],[],[]
    for row in rows:
        acts = row["actions"]
        root = cost([a["a"] for a in acts])
        base.append(root)
        before = len(states)
        if not root[0]:
            for a in acts:
                assert len(a["y"])==(4 if a["a"][0]=="partial" else 0)
                if a["y"]:
                    states.append(a["s"])
                    branch.append(cost(a["y"]))
                    first.append(a["a"][1])
        groups.append(slice(before,len(states)))
    return states,np.array(branch).reshape(-1,4),np.array(first),groups,np.asarray(base,float)


def replay(base,branch,groups,scores):
    result = base.copy()
    for i,g in enumerate(groups):
        if g.stop>g.start:
            result[i] += branch[g].mean(0) if scores is None else branch[g][scores[g].argmax()]
    return result


def study(rows,complete):
    train,test = [],[]
    for r in rows:
        (train if int(sha(r["module"]),16)%2 else test).append(r)
    mods,ids = np.unique([r["module"] for r in test],return_inverse=True)
    states,y,_,_,_ = layout(train)
    query,branch,first,groups,base = layout(test)
    d = len(states)
    mixed = [g for g in groups if g.stop>g.start and 0<branch[g,0].sum()<g.stop-g.start]
    info = dict(train=len(train),test=len(test),modules=len(mods),training_branches=d,
                positive=int(y[:,0].sum()),query=len(query),mixed=len(mixed),
                branch_counts=Counter(g.stop-g.start for g in groups),
                direct=base.sum(0).tolist(),oracle=int(base[:,0].sum()+sum(branch[g,0].any() for g in groups)),
                columns=["solved","attempts","hb","ns"])
    under = complete<.75 or len(mods)<30 or info["positive"]<100 or len(mixed)<60
    if len(query)<2 or d<2 or len(mods)<2:
        return dict(**info,blocked=True,passed=False)
    arms = {}
    timings = {}
    for arm in ("E","M","S"):
        tic = perf_counter()
        x = np.array([features(q,arm) for q in states+query],"f")
        timings[arm] = dict(features_s=perf_counter()-tic)
        if arm=="E":
            exact = x[d:]
        if arm=="M":
            info["mask_changes_mixed"] = sum(bool(np.any(exact[g]!=x[d:][g])) for g in mixed)
        feat = Features([[] for _ in x],0,x)
        items = []
        for seed in SEEDS:
            scores,t = model(feat,np.arange(d),np.arange(d,len(x)),y[:,:1].astype("f"),seed,"chain")
            items.append(replay(base,branch,groups,scores[:,0]))
            timings[arm][seed] = t
        arms[arm] = np.stack(items)
    tic = perf_counter()
    dist = np.asarray([edit(a,b)/max(len(a),len(b),1) if q else 2. for q in query
                       for a,b in [q or ([],[])]])
    timings["edit_s"] = perf_counter()-tic
    for arm,scores in [("edit",-dist),("first",np.zeros(len(first))),("cheap",-first),("random",None)]:
        arms[arm] = replay(base,branch,groups,scores)[None]
    agg = {k:dict(mean=v.sum(1).mean(0).tolist(),solved=v[:,:,0].sum(1).tolist()) for k,v in arms.items()}
    others = [k for k in arms if k!="E"]
    m = len(mods)
    delta = np.zeros((m,len(others)+1))
    gaps = [(arms["E"][:,:,0]-arms[k][:,:,0])*100 for k in others]
    np.add.at(delta,ids,np.column_stack([np.ones(len(test))]+[v.mean(0) for v in gaps]))
    rng = np.random.default_rng(20261231)
    sims = rng.multinomial(m,np.full(m,1/m),size=10000)@delta
    q = .025/len(others)
    lo,hi = np.quantile(sims[:,1:]/sims[:,:1],[q,1-q],axis=0)
    diffs = {k:dict(pp=float(v.mean()),lo=float(l),hi=float(h),seeds=v.mean(1).tolist())
             for k,v,l,h in zip(others,gaps,lo,hi)}
    best = max(others,key=lambda k:(agg[k]["mean"][0],-agg[k]["mean"][2]))
    passed = not under and all(v.mean()>=.5 and v.mean(1).min()>0 for v in gaps) and min(lo)>0
    ratio = agg["E"]["mean"][2]/agg[best]["mean"][2]
    return dict(**info,arms=agg,differences=diffs,timing=timings,best=best,work_ratio=ratio,
                underpowered=under,passed=bool(passed and ratio<=1.1))


if __name__=="__main__":
    rows,info = read(Path(sys.argv[1]))
    print(json.dumps(dict(collection=info,report=study(rows,info["complete"])),indent=2))
