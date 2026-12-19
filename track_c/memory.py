"""C07. Read a checkpoint from the first failed trajectory. No oracle at deployment."""
import gzip
import hashlib
import json
from pathlib import Path
import random
import resource
import sys
import time

import numpy as np

from lvr.bench_v2d2 import moves
from track_c.ends import SEEDS, check_stop, dense, encode, fit, save, test_set, train_set
from track_c.retry import C03_HASH

FRACTIONS = [0., .25, .5, .75, 1.]
CELLS = [(15,20),(16,24)]
BASE = 6
FEATURES = 14
ARMS = ("M","G","U","root","reverse","fraction","random","weakest","oracle")


def cached(path, make):
    if not path.exists():
        value = make()
        tmp = path.with_suffix(".tmp")
        with gzip.open(tmp,"wt",compresslevel=2) as f:
            json.dump(value,f)
        tmp.replace(path)
    with gzip.open(path,"rt") as f:
        return json.load(f)


def words(rng,n,d,count,excluded=frozenset()):
    # Generate the same sequence as ends.examples for each single (n,d) cell.
    from track_c.ends import examples
    return [(u,t,d) for u,t,_ in examples(rng,count,[(n,d)],excluded,True)]


def datasets(out,smoke):
    if smoke:
        rng = random.Random(103)
        return {"fit":words(rng,9,4,40),"toy":words(rng,10,6,30)}
    old = words(random.Random(20261219),13,16,1000)
    excluded = {v for u,t,_ in old for v in (u,t)}
    def train_pairs():
        from track_c.ends import examples
        rng = random.Random(20261220)
        src = examples(rng,20000,[(13,d) for d in (10,12,14,16)],excluded,False)
        return [(t,u,dist[u]) if rng.randrange(2) else (u,t,dist[u]) for u,t,dist in src]
    pairs = {"fit":cached(out/"fit.gz",train_pairs)}
    def test_pairs():
        rng = random.Random(20261221)
        return {f"{n}-{d}":words(rng,n,d,1000) for n,d in CELLS}
    pairs.update(cached(out/"eval.gz",test_pairs))
    return {k:[(tuple(a),tuple(b),d) for a,b,d in seq] for k,seq in pairs.items()}


def greedy(model, start, goal, d, memory=None):
    path = [start]
    conf = []
    candidate_rows = 0
    w,b,v,c = model
    for j in range(1,d+1):
        u = path[-1]
        opts = [(a,child) for a,child in moves(u) if child not in path]
        if not opts:
            break
        x = dense(np.asarray([encode(u,goal,a) for a,_ in opts]))
        z = np.maximum(0,x@w+b)@v+c
        candidate_rows += len(z)
        best = int(z.argmax())
        child = opts[best][1]
        conf.append(float(z[best]))
        path.append(child)
        if memory is not None and child in memory:
            k = memory.index(child)
            if j+k<=d:
                assert j+k==d
                cert = memory[:k+1]+path[-2::-1]
                assert len(cert)==d+1 and cert[-1]==start
                assert all(any(x==b for _,x in moves(a)) for a,b in zip(cert,cert[1:]))
                return path,conf,candidate_rows,True
        if child==goal:
            if memory is None:
                assert j==d and all(any(x==b for _,x in moves(a)) for a,b in zip(path,path[1:]))
            break
    return path,conf,candidate_rows,memory is None and path[-1]==goal


def features(path,conf,t):
    n = len(t)
    depth = len(conf)
    def mismatch(u):
        return sum(a!=b for a,b in zip(u,t))/n
    initial = [depth/20,n/16,mismatch(path[0]),len(moves(path[0]))/8,len(moves(t))/8]
    xs = []
    for j,u in enumerate(path):
        selected = conf[:j]
        xs.append([j/max(1,depth),*initial,
                   mismatch(u),len(moves(u))/8,
                   sum(a!=b for a,b in zip(path[0],u))/n,
                   min(selected,default=0)/10,sum(selected)/max(1,j)/10,
                   conf[j-1]/10 if j else 0, conf[j]/10 if j<depth else 0,
                   min(conf[j:],default=0)/10])
    return xs


def record(model, pair):
    u,t,d = pair
    start = time.perf_counter_ns()
    path,conf,rows,hit = greedy(model,u,t,d)
    fwd = time.perf_counter_ns()-start
    if hit:
        return [1,rows,fwd,[],[],0]
    start = time.perf_counter_ns()
    x = features(path,conf,t)
    overhead = time.perf_counter_ns()-start
    outcomes = []
    for checkpoint in [*path,None]:
        start = time.perf_counter_ns()
        _,_,cost,ok = greedy(model,t,checkpoint or u,d,path if checkpoint else None)
        outcomes.append([int(ok),cost,time.perf_counter_ns()-start])
    assert outcomes[0][0]>=outcomes[-1][0]
    return [0,rows,fwd,x,outcomes,overhead]


def read_fit(x,y,seed):
    rng = np.random.default_rng(seed)
    w = rng.normal(0,.3,(FEATURES,32)).astype("f")
    b = np.zeros(32,"f")
    v = rng.normal(0,.2,32).astype("f")
    c = np.zeros(1,"f")
    params = (w,b,v,c)
    moments = [[np.zeros_like(p) for p in params] for _ in range(2)]
    step = 0
    for _ in range(12):
        check_stop()
        perm = rng.permutation(len(y))
        for j in range(0,len(y),256):
            idx = perm[j:j+256]
            a = x[idx]
            h = np.maximum(0,a@w+b)
            err = (1/(1+np.exp(-(h@v+c).clip(-50,50)))-y[idx])/len(idx)
            dh = (h>0)*(err[:,None]*v)
            step += 1
            for p,m,s,g in zip(params,*moments,[a.T@dh,dh.sum(0),h.T@err,err.sum()]):
                m *= .9
                m += .1*g
                s *= .999
                s += .001*g*g
                p -= .003*(m/(1-.9**step))/(np.sqrt(s/(1-.999**step))+1e-8)
    return params


def fit_arms(rows,seed):
    failed = [r for r in rows if not r[0]]
    x = np.asarray([a for r in failed for a in r[3]],"f")
    y = np.asarray([a[0] for r in failed for a in r[4][:-1]],"f")
    assert len(x)==len(y) and x.shape[1]==FEATURES
    fraction = max(FRACTIONS,key=lambda f:sum(r[4][round(f*(len(r[3])-1))][0] for r in failed))
    m = read_fit(x,y,seed)
    x[:,BASE:] = 0
    g = read_fit(x,y,seed)
    return m,g,fraction,len(y)


def choose(x,model):
    w,b,v,c = model
    return int((np.maximum(0,x@w+b)@v+c).argmax())


def evaluate(rows,trained,seed,width):
    m,g,fraction,_ = trained
    rng = random.Random(seed)
    # Each unrelated memory comes from a different first failure in this cell.
    failures = [r for r in rows if not r[0]]
    assert len(failures)>1
    cursor = 0
    out = {arm:[] for arm in ARMS}
    for hit,rows1,ns1,features1,cost,overhead in rows:
        first = [hit,rows1,ns1,2*93*width*rows1]
        if hit:
            for arm in ARMS:
                out[arm].append(first)
            continue
        k = len(features1)
        choices = {"root":0,"reverse":-1,"fraction":round(fraction*(k-1)),
                   "random":rng.randrange(k),
                   "weakest":min(range(k-1),key=lambda j:features1[j][12]) if k>1 else 0,
                   "oracle":max(range(k),key=lambda j:cost[j][0])}
        extra = {}
        donor = failures[(cursor+1)%len(failures)][3]
        cursor += 1
        for arm,model in [("M",m),("G",g),("U",m)]:
            t0 = time.perf_counter_ns()
            x = np.asarray(features1,"f")
            if arm=="G":
                x[:,BASE:]=0
            if arm=="U":
                x[:,BASE:]=np.asarray(donor)[np.rint(np.linspace(0,len(donor)-1,k)).astype(int),BASE:]
            choices[arm] = choose(x,model)
            extra[arm] = time.perf_counter_ns()-t0+overhead
        for arm,j in choices.items():
            solved,rows2,ns2 = cost[j]
            flops = 2*93*width*(rows1+rows2)
            if arm in extra:
                flops += 2*(FEATURES+1)*32*k
            out[arm].append([solved,rows1+rows2,ns1+ns2+extra.get(arm,0),flops])
    return out


def collect(out, seed, smoke):
    out.mkdir(exist_ok=True)
    start = time.monotonic()
    data = datasets(out,smoke)
    exclusions = {} if smoke else test_set(500)
    if not smoke:
        assert hashlib.sha256(repr(exclusions).encode()).hexdigest()==C03_HASH
    x,y,_ = train_set(seed,300 if smoke else 100000,exclusions)
    digest = hashlib.sha256(repr(data).encode()).hexdigest()
    print("data",digest,time.monotonic()-start,flush=True)
    for width in (32,128):
        model = fit(seed,width,x,y)
        tables = {}
        for name,pairs in data.items():
            rows = []
            for offset in range(0,len(pairs),250):
                check_stop()
                path = out/f"{width}-{name}-{offset}.gz"
                chunk = cached(path,lambda:[record(model,pair) for pair in pairs[offset:offset+250]])
                rows.extend(chunk)
                if offset%2000==0:
                    print(width,name,offset,time.monotonic()-start,flush=True)
            assert len(rows)==len(pairs)
            tables[name]=rows
        for size in ([40] if smoke else [2000,20000]):
            start_fit = time.monotonic()
            trained = fit_arms(tables["fit"][:size],seed)
            fit_s = time.monotonic()-start_fit
            evals = {name:evaluate(rows,trained,seed,width) for name,rows in tables.items() if name!="fit"}
            save(out/f"{width}-{size}.json",dict(digest=digest,evals=evals,seed=seed,
                 slots=trained[3],fraction=trained[2],fit_s=fit_s,
                 matrix_rows={k:sum(r[1]+sum(m[1] for m in r[4]) for r in rows)
                              for k,rows in tables.items()},
                 elapsed=time.monotonic()-start,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    collect(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3]=="smoke")
