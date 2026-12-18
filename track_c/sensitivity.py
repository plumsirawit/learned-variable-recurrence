"""C00P. Exclude flagged source placements after historical deduplication. No tuning."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np

import chain_report
import count
import dispatch_report
import frontier
import gate_report
import pairs
import prefix_report
import replicate
import rewrite_report
import route
import utility
import yield_rank
from prefix import sha


def filter_starts(rows,bad):
    return [r for r in rows if str(r["line"]) not in bad.get(r["module"],{})]


def filter_files(rows,bad,arms):
    keep = []
    for r in rows:
        drop = bad.get(r["file"],{})
        if drop and r["status"]=="ok":
            r = dict(r)
            for k in arms:
                r[k] = dict(r[k],rows=[a for a in r[k]["rows"] if str(a["line"]) not in drop])
            r["clean"] = {key:t for key,t in r["clean"].items() if key.split("-")[0] not in drop}
            if not r[arms[0]]["rows"]:
                continue
        keep.append(r)
    return keep


def read19(folder):
    tasks = json.loads((folder/"manifest.json").read_text())[4:]
    rows = []
    for i,(rel,n,digest) in enumerate(tasks):
        r = json.loads((folder/(sha(rel)+".json")).read_text())
        assert (r["file"],r["source"],r["index"])==(rel,digest,i)
        rows.append(r)
    return rows


def dense(folder,flags):
    summary,rows = prefix_report.load(folder)
    rows = filter_starts(rows,flags)
    data = []
    pos = []
    for r in rows:
        a = r["actions"]
        menu = a[:4]+[a[8]]+a[5:8]
        data.append(dict(module=r["module"],x=r["x"],r=menu[:7],p=menu[7]))
        if int(sha(r["module"]),16)%5==1 and not route.prefix(data[-1])[0] and menu[4][0]=="ok":
            pos.append(len(r["x"])-2)
        r["actions"] = menu
    res = route.evaluate(data,size_study=True)
    prefix_report.assess(res,summary["complete"])
    ref = pairs.study(rows,summary["complete"])
    mods,y,hb,ns,arms,checks = frontier.regenerate(rows,ref)
    assert all(c["same_totals"] and c["replay"]==c["reference"] for c in checks.values())
    tab = frontier.tables(y,hb,mods)
    opt = frontier.observed(tab,arms,2,dict.fromkeys(arms,0))
    return dict(retained=len(rows),calibration_n=len(pos),diagnostic_cut=sorted(pos,reverse=True)[len(pos)//20],
          c08=dict(test=res["test"],always=res["arms"]["always"],count=res["arms"]["count"],verdict=res["verdict"]),
          c09=dict(exhaustive=ref["exhaustive"],fixed=ref["results"]["fixed2"],joint=ref["results"]["J"],
                   passed=ref["passed"]),c11=dict(primary=opt["comparison"]["I1"],ci=frontier.interval(tab,arms["I1"],mods)))


def study(mode,flags,folders):
    if mode=="late":
        _,_,rows = dispatch_report.read(folders["c21"])
        return dispatch_report.analyze(filter_files(rows,flags["c21"],dispatch_report.ARMS))
    if mode=="early":
        return dense(folders["c08"],flags["c08"])
    _,tr,info = count.cohort(folders["c08"],folders["c12"])
    test_info,te = replicate.population(folders["c08"],folders["c12"],folders["c14"])
    tr = filter_starts(tr,flags["c12"])
    te = filter_starts(te,flags["c14"])
    report = dict(train=len(tr),test=len(te))
    if mode=="primary":
        report["c13"] = count.transfer(tr,40)
        report["c14a"] = replicate.execution(te,test_info["complete"])
        report["c14b"] = count.transfer(te,40,replicate.DRAWS,replicate.SEED,replicate.ALPHA)
        z,meta = rewrite_report.read(folders["c17"])
        report["c17"] = rewrite_report.study(filter_starts(z,flags["c17"]),meta["complete"])
        a = gate_report.analyze(filter_files(read19(folders["c19"]),flags["c19"],("always","count")))
        # File timers include the original workload. Only filtered policy-level comparisons are meaningful.
        report["c19"] = dict(n=a["n"],failed=a["failed_replays"],mismatch=a["mismatch"],
              exclusive=[a["totals"][k]["exclusive"] for k in ("always","count")],
              solved=[a["totals"][k]["solved"] for k in ("always","count")],
              point=a["totals"]["metrics"][:3],lo=a["lo"][:3],hi=a["hi"][:3],
              underpowered=a["underpowered"],passed=a["passed"])
    elif mode=="fit":
        c = chain_report.study(tr,info["complete"])
        report["c12"] = {k:c[k] for k in ("train","test","switches","learned_pass","execution_pass","arms","contrasts")}
        c = yield_rank.study(tr,te,test_info["complete"])
        report["c15"] = dict(passed=c["passed"],gaps=c["gaps"],static=c["d_static"],
                areas={k:float(np.mean([a["area"] for a in values])) for k,values in c["results"].items()})
        c = utility.study(tr,te)
        report["c20"] = dict(passed=c["passed"],primary=c["1.0"],contrasts=c["contrasts"])
    else:
        raise ValueError(mode)
    return report


if __name__=="__main__":
    mode, audit = sys.argv[1:3]
    flags = json.loads(Path(audit).read_text())
    folders = {Path(p).name.split("-")[0]:Path(p) for p in sys.argv[3:]}
    print(json.dumps(study(mode,flags,folders),indent=2))
