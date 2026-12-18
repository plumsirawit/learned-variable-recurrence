import random
import numpy as np
from track_c.memory import greedy, evaluate, fit_arms, record, words
from track_c.ends import DIM

rng = np.random.default_rng(10)
params = (rng.normal(size=(DIM,32)),np.zeros(32),rng.normal(size=32),np.zeros(1))
# A braid step followed by a commuting swap can be joined at the middle.
path = [(2,1,2,3), (1,2,1,3)]
result = greedy(params,(1,2,3,1),path[-1],2,path)
assert result[-1] and len(result[0]) == 2
# A length-one join must be accepted.
single = greedy(params,(3,1),(1,3),1,[(1,3)])
assert single[-1]
rows = [record(params,pair) for pair in words(random.Random(103),8,3,30)]
replayed = evaluate(rows,fit_arms(rows,101),101,32)
for root,reverse,learned,oracle in zip(*(replayed[k] for k in ("root","reverse","M","oracle"))):
    assert oracle[0]>=root[0]>=reverse[0]
    assert oracle[0]>=learned[0]
    assert learned[3]>=learned[1]*2*93*32
