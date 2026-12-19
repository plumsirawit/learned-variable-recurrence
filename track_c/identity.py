"""C16. Transport crossing identifiers through positive braid proofs."""
import hashlib
import json
from pathlib import Path
import random
import sys
from time import perf_counter

import numpy as np

from lvr.bench_v2d2 import moves
from track_c.ends import SEEDS,check_stop,dense,encode,examples,fit,save,test_set
from track_c.retry import C03_HASH


def names(w,weak=False):
    strands = list(range(max(4,max(w,default=0)+1)))
    count = {}
    for i in w:
        a,b = strands[i-1:i+1]
        pair = i if weak else (min(a,b),max(a,b))
        count[pair] = count.get(pair,0)+1
        yield pair,count[pair]
        strands[i-1],strands[i] = b,a


def align(u,t,weak=False):
    target = {key:i for i,key in enumerate(names(t,weak))}
    result = tuple(target.get(k) for k in names(u,weak))
    if not weak:
        assert None not in result and len(u)==len(t)
    return result


def transport(order,a):
    p = a//2
    q = p+2+a%2
    return order[:p]+order[p:q][::-1]+order[q:]


def gain(order,a):
    # Each legal block has either 2 disjoint events or 3 pairwise incident events.
    p = a//2
    x,y = order[p:p+2]
    if a%2==0:
        return 3 if x>y else -3
    z = order[p+2]
    return 2*((x>y)+(x>z)+(y>z))-3


def window(order,a):
    p = a//2
    return [j*10+(5+max(-4,min(4,order[i]-i)) if 0<=i<len(order) and order[i] is not None else 0)
            for j,i in enumerate(range(p-3,p+6))]+[90+a%2]


def train_data(seed,size,smoke):
    old = {} if smoke else test_set(500)
    if not smoke:
        assert hashlib.sha256(repr(old).encode()).hexdigest()==C03_HASH
    excluded = {x for rows in old.values() for pair in rows for x in pair}
    cells = [(n,d) for n in (10,12) for d in range(1,7)]
    labels,offset = [],[0]
    data = {key:bytearray() for key in "REW"}
    for u,t,dist in examples(random.Random(seed),size,cells,excluded):
        e,w = align(u,t),align(u,t,True)
        for a,v in moves(u):
            data["E"].extend(window(e,a))
            data["W"].extend(window(w,a))
            data["R"].extend(encode(u,t,a))
            labels.append(dist.get(v)==dist[u]-1)
        offset.append(len(labels))
    return ({k:np.frombuffer(s,dtype=np.uint8).reshape(-1,10) for k,s in data.items()},
            np.array(labels,"f"),offset)


def rollout(u,t,depth,key,params,validate=False):
    order = align(u,t) if key.startswith("H") or key=="E" else None
    path = [u]
    seen = {u}
    scored,candidates = 0,0
    for _ in range(depth):
        opts = [(a,v) for a,v in moves(u) if v not in seen]
        if not opts:
            break
        candidates += len(opts)
        if key!="H":
            w,b,v,c = params
            if key=="W":
                order = align(u,t,True)
            x = dense(np.asarray([encode(u,t,a) if key.endswith("R") else window(order,a) for a,_ in opts]))
            scores = np.maximum(0,x@w+b)@v+c
            scored += len(opts)
        else:
            scores = [0]*len(opts)
        if key.startswith("H"):
            ix = max(range(len(opts)),key=lambda j:(gain(order,opts[j][0]),scores[j]))
        else:
            ix = int(scores.argmax())
        a,u = opts[ix]
        path.append(u)
        seen.add(u)
        if key.startswith("H") or key=="E":
            order = transport(order,a)
            if validate:
                assert order==align(u,t)
        if u==t:
            assert len(path)==depth+1
            break
    return path,scored,candidates


def evaluate(pairs,d,key,params,smoke):
    rows,witnesses = [],[]
    start = perf_counter()
    for i,(u,t) in enumerate(pairs):
        if i%100==0:
            check_stop()
        path,scored,candidates = rollout(u,t,d,key,params,smoke)
        first = path[-1]==t
        calls = len(path)-1
        if not first:
            path,s,c = rollout(t,u,d,key,params,smoke)
            path.reverse()
            scored += s
            candidates += c
            calls += len(path)-1
        success = (path[0],path[-1])==(u,t)
        if success:
            witnesses.append(path)
        rows.append([int(first),int(success),calls,scored,candidates])
    mid = perf_counter()
    for path in witnesses:
        assert len(path)==d+1 and all(any(v==z for _,z in moves(u)) for u,v in zip(path,path[1:]))
    return dict(rows=rows,elapsed=mid-start,verify=perf_counter()-mid)


def generate(out,smoke):
    rng = random.Random(333 if smoke else 20261229)
    test = {}
    for n,d in ([(9,4)] if smoke else [(15,20),(16,24),(24,6)]):
        test[f"{n}-{d}"] = [(u,t) for u,t,_ in examples(rng,12 if smoke else 1000,[(n,d)],set(),True)]
        print("generated",n,d,flush=True)
    save(out/"eval.json",test)


def worker(out,seed,smoke):
    start = perf_counter()
    data,y,offset = train_data(seed,100 if smoke else 100000,smoke)
    gen = perf_counter()-start
    evals = json.loads((out/"eval.json").read_text())
    cells = {k:[(tuple(u),tuple(t)) for u,t in pairs] for k,pairs in evals.items()}
    for n,width in ([(100,8)] if smoke else [(100000,128),(10000,128),(100000,32)]):
        tag = f"{n}-{width}"
        stats = dict(gen_s=gen,train_rows=offset[n],params=94*width+1,
                     train_matmul_flops=12*offset[n]*width*(4*92+6),models={})
        for arm in ("H","R","W","E"):
            check_stop()
            tic = perf_counter()
            model = None if arm=="H" else fit(seed,width,data[arm][:offset[n]],y[:offset[n]])
            stats["models"][arm] = perf_counter()-tic
            for key in ([arm,"H"+arm] if arm in ("R","E") else [arm]):
                for cell,pairs in cells.items():
                    print(tag,key,cell,flush=True)
                    d = int(cell.split("-")[1])
                    res = evaluate(pairs,d,key,model,smoke)
                    save(out/f"{seed}-{tag}-{key}-{cell}.json",res)
        save(out/f"{seed}-{tag}.json",stats)


def summary(out,smoke):
    cells = json.loads((out/"eval.json").read_text())
    report = {"sha256":hashlib.sha256((out/"eval.json").read_bytes()).hexdigest(),
              "columns":["forward","both","calls","scored","candidates"],"cells":{},"training":{}}
    for tag in (["100-8"] if smoke else ["100000-128","10000-128","100000-32"]):
        stats = [json.loads((out/f"{seed}-{tag}.json").read_text()) for seed in SEEDS]
        report["training"][tag] = stats
        for cell in cells:
            table = {}
            raw = {}
            for key in ("R","E","W","H","HR","HE"):
                res = [json.loads((out/f"{seed}-{tag}-{key}-{cell}.json").read_text()) for seed in SEEDS]
                a = np.array([r["rows"] for r in res])
                raw[key] = a
                table[key] = dict(mean=a.mean((0,1)).tolist(),solved=a[:,:,1].sum(1).tolist(),
                    elapsed=sum(r["elapsed"] for r in res),verify=sum(r["verify"] for r in res),
                    infer_matmul_flops=float(a[:,:,3].mean()*186*int(tag.split("-")[1])))
            report["cells"][tag+"_"+cell] = table
            if not smoke and tag=="100000-128" and cell=="15-20":
                diff = np.stack([raw["E"][:,:,1]-raw[k][:,:,1] for k in ("R","W","H")],axis=-1)
                delta = diff.mean(0)*100
                rng = np.random.default_rng(20261230)
                m = len(delta)
                sims = np.vstack([rng.multinomial(m,np.full(m,1/m),size=100)@delta/m for _ in range(100)])
                lo,hi = np.quantile(sims,[.025/3,1-.025/3],axis=0)
                ratio = table["E"]["mean"][3]/table["R"]["mean"][3]
                report["primary"] = dict(order=["R","W","H"],pp=delta.mean(0).tolist(),
                    lo=lo.tolist(),hi=hi.tolist(),seeds_pp=(100*diff.mean(1)).tolist(),scored_ratio=ratio,
                    passed=bool(min(delta.mean(0))>=3 and min(lo)>0 and diff.mean(1).min()>0 and ratio<=1.1))
    save(out/"summary.json",report)


if __name__=="__main__":
    dest,mode,phase = sys.argv[1:4]
    if phase=="generate":
        generate(Path(dest),mode=="smoke")
    elif phase=="summary":
        summary(Path(dest),mode=="smoke")
    else:
        worker(Path(dest),int(phase),mode=="smoke")
