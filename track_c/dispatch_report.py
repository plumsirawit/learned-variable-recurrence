"""C21. Post-verification frontier for live conditional allocation."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

from dispatch import ARMS,ORDERS,TACTICS
from frontier import tables,opt,hull,compare,sequence
from prefix import sha,training,stopped

COLUMNS = ("solved","calls","hb","policy_s","clean_s","combined_s")


def read(folder):
    raw = (folder/"manifest.json").read_text()
    tasks = json.loads(raw)[4:]
    assert len(tasks)==1536 and len({r[0] for r in tasks})==1536
    rows = []
    for i,(rel,n,digest) in enumerate(tasks):
        row = json.loads((folder/(sha(rel)+".json")).read_text())
        assert training(rel) and (row["file"],row["source"],row["index"])==(rel,digest,i)
        if row["status"]=="ok":
            assert all(len(row[k]["rows"])==n for k in ARMS)
        rows.append(row)
    return sha(raw),sum(x[1] for x in tasks),rows


def frontier(y,cost,mods,route,weights):
    tab = tables(y,cost,mods)
    ids = np.unique(mods,return_inverse=True)[1]
    m = len(tab)
    totals = np.zeros((m,3))
    np.add.at(totals,ids,np.column_stack([np.ones(len(mods)),route]))
    def calc(w):
        costs,hits,last = opt((w@tab.reshape(m,-1)).reshape(len(w),*tab.shape[1:]))
        n,solved,budget = (w@totals).T
        diffs = []
        detail = {}
        for i,(x,z,b) in enumerate(zip(costs,hits,budget)):
            best,l,r,p = compare(x,z,hull(x,z),b)
            diffs.append(100*(solved[i]-best)/n[i])
            if len(w)==1:
                detail = dict(expected=best,work=b,left=sequence(last[i],l),right=sequence(last[i],r),
                              right_weight=p,maximum=float(z.max()))
        return diffs,detail
    values,detail = calc(np.ones((1,m)))
    samples = []
    for i in range(0,len(weights),100):
        if stopped():
            raise InterruptedError
        samples.extend(calc(weights[i:i+100])[0])
    lo,hi = np.quantile(samples,[.0125,.9875])
    return dict(**detail,gap_pp=values[0],lo=lo,hi=hi)


def credit(r,k,idx,a):
    if a[0]!="ok":
        return False,0.
    code,t = r["clean"][f"{k}-{idx}"]
    return code==0,t


def live(r,record,counts,base):
    success = False
    verify = 0.
    for j,a in zip(record["ids"],record["actions"]):
        counts["joint"] += 1
        counts["mismatch"] += (a[0]=="ok")!=(base["actions"][j][0]=="ok")
        ok,elapsed = credit(r,record["line"],j,a)
        success |= ok
        verify += elapsed
    policy = record["ns"]*1e-9
    return [success,len(record["actions"]),record["hb"],policy,verify,policy+verify]


def analyze(rows,draws=2000):
    status = Counter(r["status"] for r in rows)
    done = [r for r in rows if r["status"]=="ok"]
    if not done:
        return dict(files=status,passed=False,blocked=True)
    y,hb,secs,mods = [],[],[],[]
    counts,types = Counter(),Counter()
    live_rows = {k:[] for k in ARMS[1:]}
    for r in done:
        counts["replays"] += len(r["clean"])
        for code,t in r["clean"].values():
            counts["rejected"] += code!=0
            counts["actual_clean_s"] += t
        for records in zip(*(r[k]["rows"] for k in ARMS),strict=True):
            base,_,route = records
            assert len({(row["line"],row["name"],row["type"]) for row in records})==1
            assert len(base["actions"])==8 and base["ids"]==list(range(8))
            types[base["type"]] += 1
            mods.append(r["file"])
            paid = [credit(r,base["line"],j,a) for j,a in enumerate(base["actions"])]
            y.append([ok for ok,t in paid])
            hb.append([a[1] for a in base["actions"]])
            secs.append([a[2]*1e-9+t for a,(_,t) in zip(base["actions"],paid)])
            for k,arm in zip(ARMS[1:],records[1:]):
                live_rows[k].append(live(r,arm,counts,base))
            n,(h,t) = route["count"]
            counts["feature_hb"] += h
            counts["feature_s"] += t*1e-9
            counts["small" if n<=10 else "medium" if n<=40 else "large"] += 1
    y = np.asarray(y)
    m = len(done)
    assert len(set(mods))==m
    results = {}
    for arm,items in live_rows.items():
        totals = dict(zip(COLUMNS,np.asarray(items).sum(0)))
        totals["file_s"] = sum(r[arm]["seconds"] for r in done)
        totals["file_plus_clean_s"] = totals["file_s"]+totals["clean_s"]
        results[arm] = totals
    a,b = np.asarray(live_rows["aesop"]),np.asarray(live_rows["route"])
    weights = np.random.default_rng(20270105).multinomial(m,np.full(m,1/m),size=draws).astype(float)
    raw = frontier(y,np.asarray(hb),mods,b[:,[0,2]],weights)
    elapsed = frontier(y,np.asarray(secs),mods,b[:,[0,5]],weights)
    union = int(y.any(1).sum())
    under = m/len(rows)<.75 or m<100 or union<100
    consistent = counts["mismatch"]<=.01*counts["joint"] and counts["rejected"]<=.01*counts["replays"]
    checks = raw["gap_pp"]>=.5 and raw["lo"]>0 and elapsed["gap_pp"]>0 and elapsed["lo"]>0
    return dict(files=status,complete=m/len(rows),modules=m,n=len(mods),duplicates=len(mods)-len(types),
                verified_union=union,menu=TACTICS,totals=results,counts=counts,hb=raw,time=elapsed,
                switches=[int((b[:,0]>a[:,0]).sum()),int((a[:,0]>b[:,0]).sum())],
                by_order=[sum(r["index"]%6==i for r in done) for i in range(len(ORDERS))],
                underpowered=under,consistent=consistent,passed=bool(checks and consistent and not under))


if __name__=="__main__":
    manifest,n,rows = read(Path(sys.argv[1]))
    print(json.dumps(dict(manifest=manifest,planned=n,**analyze(rows)),indent=2))
