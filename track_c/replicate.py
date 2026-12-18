"""C14. Compare unchanged execution rules on a fresh Mathlib train file block."""
import json
from pathlib import Path
import sys

import numpy as np

from chain_report import arrays
from count import calibrate, cohort, transfer
from frontier import compare, hull, opt, sequence, tables
from pairs import replay
from prefix_report import load

SEED = 20261227
DRAWS = 10000
ALPHA = .025


def population(old,prior,fresh):
    orig,rows,info = cohort(old,fresh)
    prev,mid = load(prior)
    assert prev["manifest"]=="4fd5f348533803c94e689464a09ffad9478002f1129471742affd4399cacd379"
    files = lambda folder:{j[0] for j in json.loads((folder/"manifest.json").read_text())}
    assert files(fresh).isdisjoint(files(prior))
    earlier = {r["type"] for r in mid}
    new = [r for r in rows if r["type"] not in earlier]
    info["c08_overlap"] = info.pop("overlap")
    info["additional_c12_overlap"] = len(rows)-len(new)
    info["retained"] = len(new)
    # Remove the legacy split summaries. All retained rows enter C14.
    for key in ("pre_overlap_actions","test","test_modules"):
        info.pop(key)
    assert calibrate(orig)==40
    return info,new


def static3(y,hb,work):
    # One hindsight control, pooling files before the subset transform.
    c,h,last = opt(tables(y,hb,np.zeros(len(y))))
    allowed = [i for i in range(256) if bin(i).count("1")<=3]
    chain = [allowed[j] for j in hull(c[0,allowed],h[0,allowed])]
    point,left,right,p = compare(c[0],h[0],chain,work)
    return dict(solved=point,left=sequence(last[0],left),right=sequence(last[0],right),
                right_weight=p,max_solved=int(h[0,allowed].max()),max_work=int(c[0,chain[-1]]))


def execution(rows,complete):
    y,hb,ns = arrays([r["actions"]+[(r["k"] or r["actions"])[3]] for r in rows])
    live = sum(r["k"] is not None for r in rows)
    assert all((r["k"] is not None)==(r["actions"][7][0]=="partial") for r in rows)
    orders = dict(K=[7,8],R=[7,3],AK=[6,7,8],AR=[6,7,3],AG=[6,3],A=[6],G=[3])
    vals = {name:replay(y,hb,ns,np.tile(a,(len(rows),1))) for name,a in orders.items()}
    mods,ids = np.unique([r["module"] for r in rows],return_inverse=True)
    m = len(mods)
    totals = np.zeros((m,4))
    diff = vals["K"]-vals["R"]
    np.add.at(totals,ids,np.column_stack((np.ones(len(y)),diff[:,0],diff[:,2],vals["R"][:,2])))
    def metric(a):
        return 100*np.column_stack((a[:,1]/a[:,0],a[:,2]/a[:,3]))
    rng = np.random.default_rng(SEED)
    sims = np.vstack([metric(rng.multinomial(m,np.full(m,1/m),size=100)@totals)
                      for _ in range(DRAWS//100)])
    point = metric(totals.sum(0,keepdims=True))[0]
    lo,hi = np.quantile(sims,[ALPHA/2,1-ALPHA/2],axis=0)
    under = complete<.75 or m<30 or live<100 or np.count_nonzero(diff[:,0])<30
    passed = not under and point[0]>=.5 and lo[0]>0 and point[1]<=10
    def switches(d):
        return [int((d==i).sum()) for i in (1,-1)]
    static = static3(y[:,:8],hb[:,:8],vals["AK"][:,2].sum())
    return dict(modules=m,n=len(y),live=live,underpowered=bool(under),passed=bool(passed),
                metrics=["gain_pp","hb_change_pct"],point=point.tolist(),lo=lo.tolist(),hi=hi.tolist(),
                columns=["solved","calls","hb","ns"],results={k:v.sum(0).tolist() for k,v in vals.items()},
                switches=switches(diff[:,0]),with_aesop=switches(vals["AK"][:,0]-vals["AR"][:,0]),
                static_at_AK=static,AK_gap_pp=100*(float(vals["AK"][:,0].sum())-static["solved"])/len(y))


def run(old,prior,fresh):
    info,rows = population(old,prior,fresh)
    if not rows:
        return {"collection":info,"blocked":"no new rows"}
    a = execution(rows,info["complete"])
    b = transfer(rows,40,DRAWS,SEED,ALPHA)
    p,l = b["point"],b["lo"]
    b["underpowered"] = info["complete"]<.75 or b["modules"]<30 or b["results"]["always"][1]<60
    b["passed"] = bool(not b["underpowered"] and p[0]>=20 and l[0]>0 and p[1]>=95 and
                       l[1]>=90 and b["net_proxy_s"]>0 and p[2]>0 and l[2]>0)
    return dict(collection=info,execution=a,count=b)


if __name__=="__main__":
    print(json.dumps(run(*(Path(s) for s in sys.argv[1:])),indent=2))
