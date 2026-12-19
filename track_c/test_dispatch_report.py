from copy import deepcopy
import json
from dispatch_report import analyze,credit

def example(i):
    key = 3 if i%2==0 else 6
    common = dict(type=i,line=3,name="name")
    ok,err = ["ok",50,200],["error",50,200]
    root = [err]*8
    root[key] = ok
    def record(ids,acts,count=None):
        return dict(seconds=1.,rows=[dict(common,ids=ids,actions=acts,hb=50,ns=200,count=count)])
    return dict(index=i,status="ok",file=f"file{i}",clean={f"3-{key}":[0,1e-7]},
                census=record(list(range(8)),root),aesop=record([6],[root[6]]),
                route=record([3,6] if key==3 else [6],[ok],[8 if key==3 else 18,[2,4]]))

rows = [example(i) for i in range(100)]
r = analyze(rows,draws=100)
assert r["passed"] and r["switches"]==[50,0] and r["verified_union"]==100
assert r["counts"]["feature_hb"]==200 and abs(r["counts"]["feature_s"]-4e-7)<1e-15
assert abs(r["hb"]["gap_pp"]-100/3)<1e-8
assert abs(r["time"]["gap_pp"]-25)<1e-8
json.dumps(r)
bad = deepcopy(rows)
for row in bad[:5]:
    for k in row["clean"]:
        row["clean"][k] = [1,.25]
assert credit(bad[0],3,3,["ok",3,1])==(False,.25)
assert not analyze(bad,draws=100)["consistent"]
