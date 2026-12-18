"""C19. Per-file paired work, clean verification, call agreement and timing."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

from prefix import sha,training

KEYS = ("solved","exclusive","early","hb","policy_s","file_s","clean_s","calls","grind",
        "counted","count_hb","count_s","claims","failed")
METRICS = ("hb_saved_pct","exclusive_recall_pct","policy_saved_s","files_saved_s","with_clean_saved_s")


def stats(row,arm):
    x = Counter()
    x["file_s"] = row[arm]["seconds"]
    for r in row[arm]["rows"]:
        x["hb"] += r["hb"]
        x["policy_s"] += r["ns"]*1e-9
        x["calls"] += len(r["actions"])
        x["grind"] += len(r["actions"])==3
        if r["count"]:
            x["counted"] += 1
            _,(count_hb,count_ns) = r["count"]
            x["count_hb"] += count_hb
            x["count_s"] += count_ns*1e-9
        if r["solved"] is not None:
            code,seconds = row["clean"][str(r["line"])+"-"+str(r["solved"])]
            x["clean_s"] += seconds
            x["claims"] += 1
            if code:
                x["failed"] += 1
            else:
                x["solved"] += 1
                x["exclusive" if r["solved"]==2 else "early"] += 1
    return [x[k] for k in KEYS]


def metrics(v):
    a,c = v.transpose(1,2,0)
    idx = KEYS.index
    diff = a-c
    divide = lambda x,y:np.divide(x,y,out=np.zeros_like(x,dtype=float),where=y>0)
    return np.column_stack((divide(diff[idx("hb")]*100,a[idx("hb")]),
                   divide(c[idx("exclusive")]*100,a[idx("exclusive")]),diff[idx("policy_s")],
                   diff[idx("file_s")],diff[idx("file_s")]+diff[idx("clean_s")]))


def analyze(records):
    status = Counter(r["status"] for r in records)
    good = [r for r in records if r["status"]=="ok"]
    info = dict(files=status,complete=len(good)/len(records))
    if not good:
        return dict(**info,blocked=True,passed=False)
    types = Counter()
    mismatch = Counter()
    unique = failures = 0
    clean_s = 0.
    for r in good:
        unique += len(r["clean"])
        for code,t in r["clean"].values():
            failures += int(code!=0)
            clean_s += t
        for a,c in zip(r["always"]["rows"],r["count"]["rows"],strict=True):
            assert (a["type"],a["name"],a["line"])==(c["type"],c["name"],c["line"])
            types[a["type"]] += 1
            for z in (a,c):
                hits = [j for j,action in enumerate(z["actions"]) if action[0]=="ok"]
                if hits!=([] if z["solved"] is None else [z["solved"]]):
                    mismatch["claim"] += 1
            if (a["solved"] if a["solved"] in (0,1) else None)!=(c["solved"] if c["solved"] in (0,1) else None):
                mismatch["early"] += 1
            for j,(x,y) in enumerate(zip(a["actions"],c["actions"])):
                if x[0]!=y[0]:
                    mismatch[str(j)] += 1
    raw = np.array([[stats(r,arm) for arm in ("always","count")] for r in good],float)
    m = len(good)
    def summary(v):
        a,c = v.sum(0)
        return dict(files=len(v),always=dict(zip(KEYS,a)),count=dict(zip(KEYS,c)),
                    metrics=metrics(v.sum(0,keepdims=True))[0].tolist())
    rng = np.random.default_rng(20270103)
    weights = rng.multinomial(m,np.full(m,1/m),size=5000)
    draws = metrics((weights@raw.reshape(m,-1)).reshape(-1,2,len(KEYS)))
    lo,hi = np.quantile(draws,[.025,.975],axis=0)
    totals = summary(raw)
    p = totals["metrics"]
    under = info["complete"]<.75 or m<30 or totals["always"]["exclusive"]<60
    ok = not under and not failures and not mismatch and p[0]>=20 and lo[0]>0 and p[1]>=95 and lo[1]>=90 and p[2]>0
    order = np.array([r["index"]%2 for r in good])
    return dict(**info,n=sum(types.values()),duplicates=sum(types.values())-len(types),
                unique_replays=unique,failed_replays=failures,actual_clean_s=clean_s,mismatch=mismatch,
                names=METRICS,totals=totals,lo=lo.tolist(),hi=hi.tolist(),
                always_first=summary(raw[order==0]),count_first=summary(raw[order==1]),
                underpowered=bool(under),passed=bool(ok),wall_passed=bool(ok and lo[-1]>0))


def run(folder):
    manifest = (folder/"manifest.json").read_text()
    files = json.loads(manifest)[4:]
    rows = []
    for i,(rel,n,digest) in enumerate(files):
        r = json.loads((folder/(sha(rel)+".json")).read_text())
        assert training(rel) and (r["file"],r["source"],r["index"])==(rel,digest,i) and 4<=n<=7
        if r["status"]=="ok":
            assert len(r["always"]["rows"])==len(r["count"]["rows"])==n
        rows.append(r)
    return dict(manifest=sha(manifest),planned=sum(f[1] for f in files),**analyze(rows))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
