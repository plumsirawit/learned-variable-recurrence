"""C18. Add exact three-strand projections and order A* siblings with frozen C16 logits."""
import hashlib
from heapq import heappop,heappush
from itertools import combinations
import json
from pathlib import Path
import random
import sys
from time import perf_counter

import numpy as np

from track_c.ends import SEEDS,check_stop,dense,fit,save
from track_c.identity import names,align,transport,gain,window,train_data,rollout
from track_c.certify_identity import lower,potential
from lvr.bench_v2d2 import sample_pair,moves,bfs

CAPS = (40,80,160,320)


def restrict(events,triple):
    order = list(triple)
    word = []
    for a,b in events:
        if a in triple and b in triple:
            i,j = sorted((order.index(a),order.index(b)))
            assert j==i+1
            order[i],order[j] = order[j],order[i]
            word.append(j)
    return tuple(word)


class Projection:
    def __init__(self,u,t,k,rank):
        src = [event for event,_ in names(u)]
        self.pairs = [frozenset(event) for event,_ in names(t)]
        triples = list(combinations(range(k),3))
        self.ids = {frozenset(g):i for i,g in enumerate(triples)}
        self.start = tuple(restrict(src,g) for g in triples)
        self.tables = [bfs(restrict(self.pairs,g)) for g in triples]
        disjoint = sum(s>r and self.pairs[r].isdisjoint(self.pairs[s])
                       for i,r in enumerate(rank) for s in rank[:i])
        self.bound = disjoint+sum(tab[w] for tab,w in zip(self.tables,self.start))
        self.entries = sum(map(len,self.tables))

    def update(self,rank,h,words,a):
        if a%2==0:
            return h-gain(rank,a)//3,words
        p = a//2
        group = self.pairs[rank[p]] | self.pairs[rank[p+1]]
        i = self.ids[group]
        j = sum(self.pairs[r]<=group for r in rank[:p])
        old = words[i]
        x,y,z = old[j:j+3]
        assert x==z and x!=y
        new = old[:j]+(y,x,y)+old[j+3:]
        change = self.tables[i][new]-self.tables[i][old]
        assert abs(change)==1
        return h+change,words[:i]+(new,)+words[i+1:]


def search(u,t,k,arm,model=None):
    rank = align(u,t)
    pattern = arm.startswith("P")
    begin = perf_counter()
    pr = Projection(u,t,k,rank) if pattern else None
    words = pr.start if pr else ()
    initial = pr.bound if pr else potential(u,rank)
    est = initial if pr else lower(initial)
    setup = perf_counter()-begin
    queue = [(est,0,0,initial,rank,words,(u,))]
    best = {u:0}
    path_out = None
    expanded = generated = serial = scored = 0
    while queue:
        f,neg,_,h,rank,words,path = heappop(queue)
        u = path[-1]
        g = -neg
        if best[u]!=g:
            continue
        if u==t:
            path_out = path
            break
        if expanded>=CAPS[-1]:
            break
        expanded += 1
        fresh = []
        for a,v in moves(u):
            generated += 1
            if best.get(v,g+2)<=g+1:
                continue
            best[v] = g+1
            fresh.append((a,v))
        if model is not None and len(fresh)>1:
            w,b,v,c = model
            inputs = dense(np.asarray([window(rank,a) for a,_ in fresh]))
            score = np.maximum(0,inputs@w+b)@v+c
            scored += len(fresh)
            fresh = [fresh[j] for j in np.argsort(-score,kind="stable")]
        for a,v in fresh:
            serial += 1
            if pr:
                new,sub = pr.update(rank,h,words,a)
                cost = new
            else:
                new,sub = h-gain(rank,a),()
                cost = lower(new)
            assert cost+g+1>=f
            heappush(queue,(g+1+cost,-g-1,serial,new,transport(rank,a),sub,path+(v,)))
    return path_out,[expanded,generated,scored,pr.entries if pr else 0,setup,est]


def greedy(u,t,d,arm,model):
    p,s,c = rollout(u,t,d,arm,model)
    exp = len(p)-1
    if p[-1]!=t:
        p,s2,c2 = rollout(t,u,d,arm,model)
        exp += len(p)-1
        p.reverse()
        s += s2
        c += c2
    return p if (p[0],p[-1])==(u,t) else None,[exp,c,s,0,0,0]


def evaluate(pairs,k,d,arm,model):
    check_stop()
    tic = perf_counter()
    if arm in ("E","greedy"):
        results = [greedy(u,t,d,"E" if arm=="E" else "H",model) for u,t in pairs]
    else:
        results = [search(u,t,k,arm,model) for u,t in pairs]
    elapsed = perf_counter()-tic
    hits = []
    for (u,t),(path,stats) in zip(pairs,results):
        assert stats[-1]<=d
        if path:
            assert path[0]==u and path[-1]==t and len(path)==d+1
            assert all(any(z==v for _,z in moves(w)) for w,v in zip(path,path[1:]))
        hits.append([int(bool(path) and stats[0]<=cap) for cap in CAPS])
    return dict(time=elapsed,hits=hits,mean=np.mean([v for _,v in results],0).tolist(),
                tight=sum(v[-1]==d for _,v in results))


def sample(rng,k,n,d,seen,count):
    pairs = []
    for _ in range(100*count):
        check_stop()
        result = sample_pair(rng,n,d,k=k)
        if result is None:
            continue
        u,t,_ = result
        key = min(u,t),max(u,t)
        if key in seen:
            continue
        seen.add(key)
        pairs.append((u,t) if rng.randrange(2)==0 else (t,u))
        if len(pairs)==count:
            return pairs
    raise RuntimeError("sampling failed")


def summary(runs,primary):
    out = {}
    for key,values in runs.items():
        hits = np.array([r["hits"] for r in values])
        out[key] = dict(solved=hits.sum(1).tolist(),time=[r["time"] for r in values],
                         mean=np.mean([r["mean"] for r in values],0).tolist(),tight=values[0]["tight"])
    if primary:
        diff = np.array([np.asarray(x["hits"])-np.asarray(y["hits"])
                         for x,y in zip(runs["PE"],runs["P"])])
        z = diff[:,:,0].mean(0)*100
        m = len(z)
        rng = np.random.default_rng(20270102)
        draws = rng.multinomial(m,np.full(m,1/m),size=10000)@z/m
        lo,hi = np.quantile(draws,[.025,.975])
        ratio = sum(out["PE"]["time"])/sum(out["P"]["time"])
        passed = z.mean()>=3 and diff[:,:,0].mean(1).min()>0 and lo>0 and ratio<=1.10 and diff[:,:,-1].sum()>=0
        out["decision"] = dict(pp=float(z.mean()),lo=float(lo),hi=float(hi),ratio=ratio,passed=bool(passed))
    return out


def main(src,out):
    assert hashlib.sha256((src/"eval.json").read_bytes()).hexdigest()==json.loads(
        Path("reports/track_c/experiments/C16.json").read_text())["sha256"]
    old = json.loads((src/"eval.json").read_text())["16-24"]
    seen = {tuple(sorted((tuple(u),tuple(t)))) for u,t in old}
    rng = random.Random(20270101)
    tic = perf_counter()
    cells = {5:sample(rng,5,14,16,set(),500),4:sample(rng,4,16,24,seen,500)}
    save(out/"pairs.json",cells)
    report = dict(caps=CAPS,columns=["expanded","generated","scored","entries","setup_s","bound"],
                  pair_sha=hashlib.sha256((out/"pairs.json").read_bytes()).hexdigest(),
                  generation_s=perf_counter()-tic,training_s=[])
    runs = {k:{a:[] for a in ("P","PE","H","HE","greedy","E")} for k in cells}
    for i,seed in enumerate(SEEDS):
        tic = perf_counter()
        data,y,_ = train_data(seed,100000,False)
        net = fit(seed,128,data["E"],y)
        report["training_s"].append(perf_counter()-tic)
        for k,pairs in cells.items():
            arms = list(runs[k])
            if i%2:
                arms.reverse()
            for a in arms:
                print(seed,k,a,flush=True)
                r = evaluate(pairs,k,16 if k==5 else 24,a,net if a.endswith("E") else None)
                save(out/f"{seed}-{k}-{a}.json",r)
                runs[k][a].append(r)
    for k in cells:
        report[str(k)] = summary(runs[k],k==5)
    save(out/"summary.json",report)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
