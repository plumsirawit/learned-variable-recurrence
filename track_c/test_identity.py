"""Independent alignment, weight and parity checks on small exact braid classes."""
from itertools import product

from track_c.identity import align,names,gain,transport,window,rollout
from lvr.bench_v2d2 import bfs,moves


def potential(word,t):
    tags = list(names(word))
    order = align(word,t)
    weights = []
    for i,x in enumerate(order):
        for j,y in enumerate(order[:i]):
            if y>x:
                weights.append(3 if set(tags[i][0]).isdisjoint(tags[j][0]) else 1)
    return sum(weights),len(weights)%2


def test():
    for t in product((1,2,3),repeat=5):
        for u,d in bfs(t).items():
            base,parity = potential(u,t)
            assert base<=3*d and parity==d%2
            order = align(u,t)
            for a,v in moves(u):
                assert transport(order,a)==align(v,t)
                assert gain(order,a)==base-potential(v,t)[0]
                assert len(set(window(order,a)))==10
            if d:
                path,rows,_ = rollout(u,t,d,"H",None,True)
                assert rows==0 and (path[-1]!=t or len(path)==d+1)
    assert align((1,2,1),(2,1,2))==(2,1,0)
    assert align((1,2,1),(2,1,2),True)==(1,0,None)


if __name__=="__main__":
    test()

from track_c.certify_identity import astar,lower,potential as weighted
for t in product((1,2,3),repeat=4):
    for u,d in bfs(t).items():
        p,_,_ = astar(u,t,100)
        assert p and len(p)==d+1 and lower(weighted(u,align(u,t)))<=d
