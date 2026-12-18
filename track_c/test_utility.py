"""Check C20 conditional utility against enumeration and numerical derivatives."""
import json
import numpy as np
from utility import LISTS,choose,play,gradient,outputs,study

rng = np.random.default_rng(21)
z = rng.normal(size=(4,128))
y = rng.random((4,8))<.5
h = rng.integers(1,20,(4,8))
p,c,_ = outputs(z)
for cond in (True,False):
    def loss(x):
        a = x.reshape(4,8,8,2)[:,:,:,0]
        _,b,_ = outputs(x)
        cost = np.logaddexp(0,a)-a*y[:,None,:]+b-h[:,None,:]*np.log(b)
        if cond:
            cost *= ((~y[:,:,None])|np.eye(8,dtype=bool))
        return cost.sum()/x.size
    grad = gradient(z,y,h,cond)
    for i in range(z.shape[1]):
        v = np.zeros_like(z)
        v[i%4,i] = 1e-6
        assert abs(grad[i%4,i]-(loss(z+v)-loss(z-v))/2e-6)<1e-7
for arm in ("C","D","S"):
    for lam in (0,.1,1e6):
        ix = choose(p,c,lam,arm)
        for r in range(len(z)):
            def value(entry):
                i,j = entry
                if i<0:
                    return 0
                v = p[r,i,i]-lam*c[r,i,i]
                if j<0:
                    return v
                if arm=="S":
                    return -np.inf
                k = j if arm=="D" else i
                return v+(1-p[r,i,i])*(p[r,k,j]-lam*c[r,k,j])
            assert ix[r]==np.argmax(list(map(value,LISTS)))
for ix,entry in enumerate(LISTS):
    result = play((y,h,h*10),np.full(4,ix))
    for r in range(4):
        cost = calls = win = 0
        for a in entry:
            if a>=0 and not win:
                cost += h[r,a]
                calls += 1
                win = y[r,a]
        assert list(result[r])==[win,calls,cost,cost*10]

rows = [dict(actions=[["ok" if a else "error",int(v),int(v)*10] for a,v in zip(y[i%4],h[i%4])],
             module=str(i%10),x=["a","b",str(i%4)]) for i in range(100)]
rows[0]["actions"][6][0] = "ok"
r = study(rows,rows)
assert not r["passed"] and len(r["contrasts"])==6
json.dumps(r)
