"""C10. Reuse the frozen counterfactual tables from C07. No new search."""
import gzip
import json
from pathlib import Path
import random
import sys

import numpy as np
from track_c.memory import evaluate, fit_arms, SEEDS
from track_c.ends import check_stop

BUDGETS = (0,1,2,4,8,100)


def order(fit):
    remaining = [r[4][:-1] for r in fit if not r[0] and not r[4][0][0]]
    schedule = []
    while len(schedule)<20:
        def hits(j):
            return sum(opts[round(j/20*(len(opts)-1))][0] for opts in remaining)
        best = max((j for j in range(1,21) if j not in schedule),key=hits)
        schedule.append(best)
        remaining = [opts for opts in remaining if not opts[round(best/20*(len(opts)-1))][0]]
    return schedule


def curve(rows,schedule,seed):
    rng = random.Random(seed)
    totals = np.zeros((3,len(BUDGETS),3),np.int64)
    for hit,first,_,_,outcomes,_ in rows:
        if hit:
            totals += np.array([1,first,0])
            continue
        costs = outcomes[:-1]
        k = len(costs)-1
        early = list(range(1,k+1))
        shuffle = rng.sample(early,k)
        fractions = [round(j/20*k) for j in schedule]
        # d24 can have more than 20 nonroot states. Finish the exhaustive
        # comparison in ascending index order after all fraction targets.
        greedy = list(dict.fromkeys([0]+fractions+early))[1:]
        for a,ranking in enumerate((greedy,early,shuffle)):
            assert sorted(ranking)==early
            success,work,_ = costs[0]
            work += first
            i = 0
            for j,b in enumerate(BUDGETS):
                while not success and i<min(b,k):
                    success,more,_ = costs[ranking[i]]
                    work += more
                    i += 1
                totals[a,j] += [success,work,i]
    assert len(set(totals[:,-1,0]))==1
    return totals/len(rows)


def summarize(data):
    means = np.mean(data,axis=0)
    base,upper = means[0,[0,-1],0]
    assert upper>base
    def stats(z):
        return dict(solved_pct=round(100*z[0],3),rows=round(z[1],3),extra=round(z[2],3),
                    recovered_pct=round(100*(z[0]-base)/(upper-base),3))
    return {name:{str(b) if b<100 else "all":stats(z) for b,z in zip(BUDGETS,out)}
            for name,out in zip(("fixed","early","random"),means)}


def chunks(path,key,n):
    for j in range(0,n,250):
        check_stop()
        with gzip.open(path/f"128-{key}-{j}.gz","rt") as f:
            rows = json.load(f)
            assert len(rows)==250
            yield from rows


def study(folder):
    curves = {}
    controls = {}
    orders = {}
    for seed in SEEDS:
        path = folder/str(seed)
        fit = list(chunks(path,"fit",20000))
        model = fit_arms(fit[:2000],seed)
        orders[seed] = order(fit[:2000])
        original = json.loads((path/"128-2000.json").read_text())["evals"]
        for key in ("holdout","15-20","16-24"):
            rows = fit[2000:] if key=="holdout" else list(chunks(path,key,1000))
            tested = evaluate(rows,model,seed,128)
            if key!="holdout":
                for name,arm in tested.items():
                    assert [v[0] for v in arm]==[v[0] for v in original[key][name]]
            controls.setdefault(key,[]).append({a:round(100*sum(v[0] for v in tested[a])/len(rows),4)
                                              for a in ("M","G","U","root","oracle")})
            curve1 = curve(rows,orders[seed],seed)
            assert int(round(curve1[0,-1,0]*len(rows)))==sum(v[0] for v in tested["oracle"])
            assert int(round(curve1[0,0,0]*len(rows)))==sum(v[0] for v in tested["root"])
            curves.setdefault(key,[]).append(curve1)
    return dict(orders=orders,controls=controls,curves={k:summarize(v) for k,v in curves.items()})


if __name__=="__main__":
    # Edge case of rounding all fractions onto just two nonroot targets.
    toy = [[1,3,0,[],[],0],[0,3,0,[],[[0,4,0],[0,2,0],[1,3,0],[0,4,0]],0]]
    sequence = order(toy)
    assert sequence[0]==15
    z = curve(toy,sequence,17)
    assert z[0,1].tolist()==[1.,6.5,.5] and z[1,1].tolist()==[.5,6.,.5]
    if len(sys.argv)==2:
        print(json.dumps(study(Path(sys.argv[1])),indent=2))
