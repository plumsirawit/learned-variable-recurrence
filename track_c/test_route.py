import json
import numpy as np
def fixture():
    for i in range(100):
        trial = [["error",i+1,30] for _ in range(7)]
        trial[4][0] = "ok" if i % 2 else "error"
        yield dict(module=str(i), x=["d:1","n:3"], r=trial, p=["partial",5,10])
from route import evaluate, threshold

assert threshold(np.arange(20), np.ones(20,bool))==1
result = evaluate(list(fixture()))
assert result["arms"]["always"][2] >= result["arms"]["never"][2]
assert result["underpowered"]
assert result["costs"]["F-17"]["params"] > result["costs"]["X-17"]["params"]
json.dumps(result)

from route import Features, train, scores
ids = np.arange(125)
extra = np.arange(125,dtype="f")[:,None]/100
lazy = Features([[i%3] for i in ids], 3, extra)
dense = np.column_stack([np.eye(3,dtype="f")[ids%3],extra])
assert np.array_equal(lazy[ids],dense)
predictions = [scores(train(arr,ids,ids%2==0,extra[:,0],17),arr) for arr in (lazy,dense)]
assert np.allclose(*predictions)

from prefix_report import assess
result = evaluate(list(fixture()),size_study=True)
assess(result,1.)
assert result["verdict"]["decision"]=="underpowered"
assert result["arms"]["count"]==result["arms"]["always"]
assert result["count_vs_always"]==[0.,0.,0.]
json.dumps(result)
