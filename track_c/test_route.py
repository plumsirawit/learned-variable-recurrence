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
