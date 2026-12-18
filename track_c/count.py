"""C13. Transfer the exact C08 count threshold before fitting on any C12 labels."""
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np

from frontier import tables, opt, hull, compare
from prefix_report import load
from route import prefix


def cohort(old,folder):
    old_info,orig = load(old)
    info,fresh = load(folder)
    first = json.loads((old/"manifest.json").read_text())
    second = json.loads((folder/"manifest.json").read_text())
    assert not {r[0] for r in first}.intersection(r[0] for r in second)
    assert old_info["unique"]==22249
    types = {r["type"] for r in orig}
    data = [r for r in fresh if r["type"] not in types]
    info["overlap"] = len(fresh)-len(data)
    info["retained"] = len(data)
    info["pre_overlap_actions"] = info.pop("actions",[])
    return orig,data,info


def calibrate(rows):
    calibration = []
    held = []
    for r in rows:
        a = r["actions"]
        closed,hb,_,_ = prefix(dict(r=a[:7],p=a[7]))
        b = int(hashlib.sha256(r["module"].encode()).hexdigest(),16)%5
        n = len(r["x"])-2
        if b==1 and not closed and a[8][0]=="ok":
            calibration.append(n)
        if b==0:
            held.append((not closed,n,hb,a[8]))
    assert len(calibration)==133
    cut = sorted(calibration,reverse=True)[len(calibration)//20]
    last = [a for miss,n,_,a in held if miss and n<=cut]
    assert len(last)==3363 and sum(a[0]=="ok" for a in last)==61
    assert sum(h for _,_,h,_ in held)+sum(a[1] for a in last)==1173243876
    return cut


def transfer(rows,cut,draws=5000,seed=20261226,alpha=.05):
    assert draws>0 and draws%100==0 and 0<alpha<1
    actions = [[r["actions"][i] for i in (0,1,3)] for r in rows]
    mods = [r["module"] for r in rows]
    y = np.array([[a[0]=="ok" for a in r] for r in actions])
    hb,ns = [np.array([[a[i] for a in r] for r in actions],np.int64) for i in (1,2)]
    start = time.perf_counter_ns()
    accept = np.array([len(r["x"])-2<=cut for r in rows])
    overhead = time.perf_counter_ns()-start
    survive = ~y[:,:2].any(1)
    rng = np.random.default_rng(seed)
    q = float(accept[survive].mean())
    def record(take):
        mask = np.column_stack((np.ones(len(y)),~y[:,0],take*survive))
        success = (y[:,2]*mask[:,2])
        return np.column_stack((mask[:,2],success,success+(~survive),(hb*mask).sum(1),(ns*mask).sum(1)))
    raw = {key:record(v) for key,v in (("always",1),("skip",0),("count",accept),("random",q))}
    # random is an exact expectation over independent Bernoulli routing.
    tab = tables(y,hb,mods)
    ids = np.unique(mods,return_inverse=True)[1]
    totals = np.zeros((len(tab),6))
    np.add.at(totals,ids,np.column_stack((np.ones(len(rows)),raw["always"][:,1],raw["count"][:,1],
                    raw["always"][:,3],raw["count"][:,3],raw["count"][:,2])))
    def metrics(weights):
        n,exclusive,kept,work,cost,hits = (weights@totals).T
        block = (weights@tab.reshape(len(tab),-1)).reshape(len(weights),*tab.shape[1:])
        x,z,_ = opt(block)
        base = np.array([compare(a,b,hull(a,b),c)[0] for a,b,c in zip(x,z,cost)])
        return np.column_stack((100*(1-cost/work),100*np.divide(kept,exclusive,
                  out=np.zeros_like(kept),where=exclusive>0),100*(hits-base)/n))
    point = metrics(np.ones((1,len(tab))))[0]
    sims = np.vstack([metrics(rng.multinomial(len(tab),np.full(len(tab),1/len(tab)),size=100))
                      for _ in range(draws//100)])
    lo,hi = np.percentile(sims,[alpha*50,100-alpha*50],axis=0)
    values = {k:v.sum(0).tolist() for k,v in raw.items()}
    net_s = (values["always"][4]-values["count"][4]-overhead)/1e9
    return dict(cut=cut,modules=len(tab),n=len(y),columns=["last_calls","exclusive","solved","hb","ns"],
                results=values,acceptance=q,lookup_ns=overhead,net_proxy_s=net_s,
                metrics=["hb_saving_pct","exclusive_recall_pct","static_gap_pp"],
                point=point.tolist(),lo=lo.tolist(),hi=hi.tolist())


def run(old,folder):
    prior,rows,info = cohort(old,folder)
    if not rows:
        return {"blocked":"no usable C12 rows"}
    result = transfer(rows,calibrate(prior))
    p,l = result["point"],result["lo"]
    insufficient = info["complete"]<.75 or result["modules"]<30 or result["results"]["always"][1]<60
    meets = p[0]>=20 and l[0]>0 and p[1]>=95 and l[1]>=90 and result["net_proxy_s"]>0 and l[2]>0 and p[2]>0
    return dict(manifest=info["manifest"],underpowered=insufficient,passed=bool(meets and not insufficient),**result)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
