"""C15 toy checks. No Mathlib rows loaded."""
import json

import numpy as np

from yield_rank import area,gradient,study

u = np.array([0.,3.,.2])
v = np.array([2.,1.,.05])
z = np.array([[.1,-.6],[2.,1.],[.1,.1]])
for name in ("E","D","L","P"):
    def loss(z):
        def L(x,a,b):
            return (a*np.logaddexp(0,-x)+b*np.logaddexp(0,x)).sum()
        s,t = z.T
        if name=="E":
            return (L(s,u,1)+L(t,v,1))/2
        return L(s-t,u,1 if name=="P" else v)
    for idx in np.ndindex(z.shape):
        change = np.zeros_like(z)
        change[idx] = 1e-6
        assert abs((loss(z+change)-loss(z-change))/2e-6-gradient(z,u,v,name)[idx])<1e-7

rng = np.random.default_rng(10)
for _ in range(10):
    n = 18
    out = rng.integers(1,100,(n,3))
    out[:,0] %= 2
    ids = np.arange(n)%3
    score = rng.integers(0,5,n)
    weights = np.array([[1.,1.,1.,1.],[2.,0.,1.,1.],[3.,1.,0.,0.]])
    a,b = area(score,out,ids,4,weights)
    assert np.isclose(a["area"],b[0])
    for w,value in zip(weights,b):
        y,h = out[:,0]*w[ids],out[:,1]*w[ids]
        pair = sum(y[i]*h[j]*((score[i]>score[j])+.5*(score[i]==score[j]))
                   for i in range(n) for j in range(n))
        assert np.isclose(pair/(y.sum()*h.sum()),value)
    assert area(np.ones(n),out,ids,4,weights)[0]["area"]==.5

rows = []
for i in range(240):
    root = [["error",i%5+1,10] for _ in range(8)]
    root[[0,3,6,6][i%4]][0] = "ok"
    rows.append(dict(module=f"f{i//4}",actions=root,x=["a",str(i%4)]))
result = study(rows,rows,1.)
assert result["test_pos"]==result["n_test"]==120
assert result["early"][:2]==[120,420]
assert result["results"]["random"][0]["area"]==.5 and not result["passed"]
json.dumps(result)
