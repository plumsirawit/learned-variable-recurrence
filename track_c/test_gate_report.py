from copy import deepcopy
import json

from gate_report import analyze

err,ok = ["error",2,4],["ok",3,4]
def record(i):
    a = dict(name="f",line=3,type=i,solved=2,actions=[err,err,ok],hb=9,ns=20,count=None)
    c = dict(a,actions=list(a["actions"]),hb=10,ns=21,count=[4,[1,1]])
    b = dict(a,solved=None,name="g",line=4,actions=[err]*3,type=200+i,hb=30,ns=42)
    d = dict(b,actions=[err,err],count=[41,[1,1]],hb=5,ns=11)
    return dict(status="ok",index=i,clean={"3-2":[0,1]},
                always=dict(seconds=3,rows=[a,b]),count=dict(seconds=2,rows=[c,d]))


rows = [record(i) for i in range(100)]
r = analyze(rows)
assert r["passed"] and r["wall_passed"] and r["n"]==200
assert r["totals"]["count"]["count_hb"]==200 and abs(r["totals"]["count"]["count_s"]-2e-7)<1e-15
assert r["totals"]["metrics"][1]==100 and r["lo"][-1]==100 and r["actual_clean_s"]==100
json.dumps(r)
broken = deepcopy(rows)
broken[0]["clean"]["3-2"][0]=1
assert not analyze(broken)["passed"]
broken = deepcopy(rows)
broken[0]["count"]["rows"][0]["actions"][2]=err
assert not analyze(broken)["passed"]
