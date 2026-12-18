from itertools import product

from lvr.bench_v2d2 import bfs,moves
from track_c.project import Projection,search,align,lower,potential,transport

for k,n in [(4,5),(5,4)]:
    for t in product(range(1,k),repeat=n):
        for u,d in bfs(t).items():
            rank = align(u,t)
            pr = Projection(u,t,k,rank)
            assert lower(potential(u,rank))<=pr.bound<=d and (pr.bound-d)%2==0
            for a,v in moves(u):
                h,w = pr.update(rank,pr.bound,pr.start,a)
                other = Projection(v,t,k,transport(rank,a))
                assert (other.bound,other.start)==(h,w)
            for a in ("P","H"):
                path,_ = search(u,t,k,a)
                assert path and len(path)==d+1
