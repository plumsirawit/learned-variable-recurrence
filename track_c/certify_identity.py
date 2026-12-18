"""C16V. Recompute all claimed primary E outcomes and compare to a conventional A*."""
import hashlib
from heapq import heappop,heappush
import json
from pathlib import Path
import sys
from time import perf_counter

from track_c.identity import names,align,transport,gain,rollout,train_data
from track_c.ends import save,fit,SEEDS,check_stop
from track_c.retry import verify
from lvr.bench_v2d2 import moves


def potential(u,order):
    tags = [set(p) for p,i in names(u)]
    return sum(3 if tags[i].isdisjoint(tags[j]) else 1
               for i,x in enumerate(order) for j,y in enumerate(order[:i]) if y>x)


def lower(h):
    # The weighted sum has the same parity as the number of inversions.
    a = (h+2)//3
    return a+(a-h)%2


def astar(u,t,cap):
    order = align(u,t)
    h = potential(u,order)
    queue = [(lower(h),0,0,h,order,(u,))]
    best = {u:0}
    popped = generated = 0
    while queue:
        f,neg,_,h,rank,path = heappop(queue)
        g = -neg
        u = path[-1]
        if g!=best[u]:
            continue
        if u==t:
            return path,popped,generated
        if popped>=cap:
            break
        popped += 1
        for a,v in moves(u):
            generated += 1
            if best.get(v,g+2)<=g+1:
                continue
            best[v] = g+1
            nxt = h-gain(rank,a)
            heappush(queue,(g+1+lower(nxt),-g-1,generated,nxt,transport(rank,a),path+(v,)))
    return None,popped,generated


def evaluate_search(pairs):
    table = {}
    for cap in (20,40,80,160,320):
        timings = []
        for _ in range(3):
            check_stop()
            tic = perf_counter()
            results = [astar(u,t,cap) for u,t in pairs]
            timings.append(perf_counter()-tic)
        paths = [p for p,_,_ in results if p]
        for (u,t),(p,_,_) in zip(pairs,results):
            if p:
                assert p[0]==u and p[-1]==t and len(p)==21
                assert all(v in dict(moves(w)).values() for w,v in zip(p,p[1:]))
        table[cap] = dict(solved=len(paths),expanded=sum(k for _,k,_ in results),
                          generated=sum(n for _,_,n in results),times=timings,mean=sum(timings)/3)
    return table


def retry(u,t,params,validate):
    p,s,c = rollout(u,t,20,"E",params,validate)
    path = p
    first = p[-1]==t
    calls = len(p)-1
    if not first:
        path,s2,c2 = rollout(t,u,20,"E",params,validate)
        s += s2
        c += c2
        calls += len(path)-1
    win = path[-1]==(t if first else u)
    return path if win else None,[int(first),int(win),calls,s,c]


def sacrifice(path):
    seen = set()
    for u,v in zip(path,path[1:]):
        seen.add(u)
        order = align(u,path[-1])
        scores = {z:gain(order,a) for a,z in moves(u) if z not in seen}
        if scores[v]<max(scores.values()):
            return True
    return False


def run(src,out):
    recorded = json.loads((src/"summary.json").read_text())
    reference = json.loads(Path("reports/track_c/experiments/C16.json").read_text())
    assert recorded["sha256"]==reference["sha256"]
    for key in ("mean","solved"):
        assert recorded["cells"]["100000-128_15-20"]["E"][key]==reference["cells"]["100000-128_15-20"]["E"][key]
    eval_file = src/"eval.json"
    assert hashlib.sha256(eval_file.read_bytes()).hexdigest()==json.loads((src/"summary.json").read_text())["sha256"]
    pairs = [(tuple(u),tuple(t)) for u,t in json.loads(eval_file.read_text())["15-20"]]
    assert len(pairs)==1000
    bounds = [lower(potential(u,align(u,t))) for u,t in pairs]
    assert max(bounds)<=20 and all(b%2==0 for b in bounds)
    report = dict(tight=bounds.count(20),search=evaluate_search(pairs),models=[])
    paths = set()
    for seed in SEEDS:
        check_stop()
        data,y,_ = train_data(seed,100000,False)
        model = fit(seed,128,data["E"],y)
        want = json.loads((src/f"{seed}-100000-128-E-15-20.json").read_text())["rows"]
        tic = perf_counter()
        timed = [retry(u,t,model,False) for u,t in pairs]
        elapsed = perf_counter()-tic
        checked = [retry(u,t,model,True) for u,t in pairs]
        assert checked==timed and [r for _,r in checked]==want
        wins = below = 0
        for path,r in checked:
            if path:
                wins += 1
                below += sacrifice(path)
                paths.add(tuple(path if r[0] else path[::-1]))
        report["models"].append(dict(seed=seed,solved=wins,sacrifice=below,seconds=elapsed))
        print("reconstructed",seed,flush=True)
    report["mean_s"] = sum(m["seconds"] for m in report["models"])/3
    report["cap"] = max([c for c,x in report["search"].items() if x["mean"]<=report["mean_s"]],default=0)
    report["unique"] = len(paths)
    report["batches"] = []
    paths = sorted(paths)
    for i in range(0,len(paths),96):
        check_stop()
        tic = perf_counter()
        digest = verify(out/f"proof{i}.lean",paths[i:i+96])
        report["batches"].append(dict(start=i,sha256=digest,s=perf_counter()-tic))
        save(out/"progress.json",report)
    save(out/"summary.json",report)


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
