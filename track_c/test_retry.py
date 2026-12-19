"""Certificate and summary checks with no training or evaluation data."""
import numpy as np

from track_c.retry import ARMS, certificate, summarize, transform, rollout
from track_c.ends import DIM
from lvr.bench_v2d2 import moves

weights = (np.zeros((DIM,2)), np.zeros(2), np.zeros(2), np.zeros(1))
for pair in [((1,3),(3,1)), ((1,2,1),(2,1,2)), ((3,2,3),(2,3,2))]:
    for mode in ARMS:
        if mode=="branch":
            continue
        path, calls, rows = rollout(pair,1,weights,mode,0)
        assert path==pair and calls==rows==1
        assert "example" in certificate(path)
        assert transform(transform(pair[0],mode),mode)==pair[0]
try:
    certificate(((1,2),(2,1)))
    raise AssertionError("accepted invalid relation")
except ValueError:
    pass
a = np.ones((3,4,len(ARMS)+1,3),int)
a[:,:,0,0] = 0
report = summarize([dict(rows=a,witnesses=4,verify_s=1,timing_s={k:0 for k in ("first",*ARMS)})])
assert not report["passed"] and report["table"]["first"]["pct"]==0
