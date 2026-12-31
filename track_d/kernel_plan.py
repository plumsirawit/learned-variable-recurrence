"""E29b. Fixed versus expanded token pools, nested components and paired tails."""
import json
import os
import torch

from .control import ROOT, start, blocked, atomic
from .data import sha
from .disjoint import ACTIONS, BLOCKS, SHORT, TAIL, SEEDS
from .joint_fit import inputs, read
from .kernel_pool import OUT as K, load
from .recipe_data import audit

OUT=ROOT/'kernel-plan'
MODES=('fixed','expanded')
SIZES=((11956,35870,47826),(23913,71739,86612))
K_SHA='9e32c5f97f0e0e876cafeb54726e30ff156c99e6be987481b0aefb6e0abe6f4b'
INDEX='91dbaec7cbefdcb0559a1627e95722a65ca435cc4c589b57853cae7edeb2e329'


def repeat_first(pool,n,gen):
    if not 0<len(pool)<=n or len(pool.unique())!=len(pool):
        raise ValueError('nonunique or undersampled pool')
    rounds=[pool]
    for _ in range((n-1)//len(pool)):
        rounds.append(pool[torch.randperm(len(pool),generator=gen)])
    return torch.cat(rounds)[:n]


def plan(prefix,tail,kstart,seed):
    steps=SHORT-TAIL
    if prefix.shape!=(steps,32) or tail.shape!=(TAIL,32):
        raise ValueError('unexpected E23 shape')
    gen=torch.Generator().manual_seed(890000+seed)
    ks=torch.randperm(SIZES[1][2],generator=gen)+kstart
    ids={}
    for mode,(c,h,k) in zip(MODES,SIZES,strict=True):
        formal=prefix[:,:8].flatten()
        states=prefix[:,8:].flatten()
        if mode=='expanded':
            x=formal[:4*steps]
            y=states[:12*steps]
        else:
            x=repeat_first(formal[:c],4*steps,gen)
            y=repeat_first(states[:h],12*steps,gen)
        z=repeat_first(ks[:k],16*steps,gen)
        if not (x.min()>=ACTIONS and x.max()<ACTIONS+BLOCKS<=y.min() and y.max()<kstart<=z.min()):
            raise ValueError('component drift')
        if tuple(t.unique().numel() for t in (x,y,z))!=(c,h,k):
            raise ValueError('coverage')
        dense=torch.cat([u.view(steps,-1) for u in (x,y,z)],1)
        ids[mode]=torch.cat([dense,tail])
    if not torch.isin(ids['fixed'][:-TAIL].unique(),ids['expanded'][:-TAIL].unique()).all():
        raise ValueError('pools must nest')
    return ids


def build(seed):
    start()
    OUT.mkdir(exist_ok=True)
    path=OUT/f'{seed}.pt'
    if path.exists():
        raise FileExistsError(path)
    info,b=inputs(seed,'cpu')
    pool=read(K/'pool.json')
    overlap=read(K/'overlap.json')
    if (pool['alphabet']!=info['alphabet'] or sha((K/'pool.pt').read_bytes())!=K_SHA
            or overlap['by_seed'][str(seed)]['overlap512']!=0):
        raise ValueError('source drift')
    keep=load(K/'blocks.json',INDEX)
    data=torch.load(K/'pool.pt',weights_only=True,map_location='cpu')
    blocks=data.unfold(0,513,512)[keep]
    n=len(b['data'])
    joined=torch.cat([b['data'],torch.stack([blocks[:,:-1],blocks[:,1:]],dim=1)])
    tail=b['draws']['broad'][-TAIL:]
    ids=plan(b['draws']['broad'][:-TAIL],tail,n,seed)
    draws={}
    for mode,size in zip(MODES,SIZES,strict=True):
        x=ids[mode]
        a,z=audit(joined,x[:-TAIL]),audit(joined,x[-TAIL:])
        if (a['targets']!=104857600 or a['unique']!=sum(size) or z!=info['draws']['broad'][1]
            or not torch.equal(tail,x[-TAIL:]) or blocked()):
            raise ValueError('target or action mismatch')
        draws[mode]=[a,z]
    tmp=path.with_suffix('.tmp')
    torch.save(dict(data=joined,draws=ids,panels=b['panels']),tmp)
    os.replace(tmp,path)
    meta=dict(seed=seed,alphabet=info['alphabet'],sha256=sha(path.read_bytes()),kernel=K_SHA,
              original=info['sha256'],index=INDEX,draws=draws,kstart=n)
    atomic(path.with_suffix('.json'),json.dumps(meta,indent=2))
    print(seed,meta['sha256'],draws,flush=True)


if __name__=='__main__':
    for seed in SEEDS:
        build(seed)
