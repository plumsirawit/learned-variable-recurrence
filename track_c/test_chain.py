"""Self-contained synthetic checks. No real holdout data loaded."""
import json
import numpy as np
from count import transfer
from chain_report import study,extra

scores = np.zeros((2,14))
scores[:,2] = scores[:,9] = 1.
assert extra(scores,np.array([True,False])).tolist()==[[2,9],[2,0]]
rows = []
for i in range(120):
    root = [["error",1,3] for _ in range(8)]
    keep = [["error",1,3] for _ in range(7)]
    if i%4==0:
        root[0][0] = "ok"
    if i%4==1:
        root[3][0] = "ok"
        root[7][0]="partial"
    if i%4==2:
        root[7][0]="ok"
    if i%4==3:
        root[7][0]="partial"
        keep[3][0]="ok"
    live = root[7][0]=="partial"
    rows.append(dict(module=f"file{i//4}",actions=root,k=keep if live else None,
                     f=["live"] if live else None,x=["short"]*(i%4+1)+["n:1","d:2"]))
v = transfer(rows,2)
assert v["results"]["count"][1:3]==[30,60]
assert v["results"]["always"][1:3]==[30,60]
assert v["results"]["random"][1]==10
assert v["point"][0]>0 and v["point"][1]==100
s = study(rows,1.)
assert s["oracle"]==s["test"] and s["root_union"]==s["test"]*.75
assert s["switches"]==[s["test"]//4]*2
assert sum(s["probe"].values())==s["test"]
assert s["arms"]["K3"]["solved"]==[s["test"]//2]
assert s["underpowered"]["execution"] and not s["learned_pass"]
json.dumps(s)

from replicate import execution
v = execution(rows,1.)
assert v["switches"]==[30,30] and v["with_aesop"]==[30,30]
assert v["results"]["K"]==[60,210,210,630]
assert v["static_at_AK"]["max_solved"]==90
assert not v["passed"] and v["underpowered"]
json.dumps(v)
