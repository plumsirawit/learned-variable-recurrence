import itertools
import numpy as np
from frontier import tables,opt,hull,compare,sequence

rng = np.random.default_rng(101)
for n in range(1,6):
    for _ in range(5):
        y = rng.random((10,n))<.3
        c = rng.integers(1,50,y.shape)
        t = tables(y,c,np.arange(10)%2)
        for z in (t.sum(0),t[0]+3*t[1]):
            weight = np.ones(10) if np.array_equal(z,t.sum(0)) else 1+2*(np.arange(10)%2)
            costs,hits,last = opt(z[None])
            x,h = costs[0],hits[0]
            def brute(seq):
                alive = np.ones(10,bool)
                work = 0
                for a in seq:
                    work += (weight*alive*c[:,a]).sum()
                    alive &= ~y[:,a]
                return work,weight[~alive].sum()
            for mask in range(1<<n):
                seq = sequence(last[0],mask)
                assert sorted(seq)==[i for i in range(n) if mask&(1<<i)]
                assert brute(seq)==min(map(brute,itertools.permutations(seq)))==(x[mask],h[mask])
            chain = hull(x,h)
            for budget in np.linspace(0,x.max()+5,11):
                direct = max(h[x<=budget])
                for a,b in itertools.product(np.where(x<=budget)[0],np.where(x>budget)[0]):
                    direct = max(direct,h[a]+(h[b]-h[a])*(budget-x[a])/(x[b]-x[a]))
                assert abs(direct-compare(x,h,chain,budget)[0])<1e-8
