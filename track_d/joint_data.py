"""Extend the H stream and construct nested source/goal block schedules."""
import json
import os
import torch
from .control import ROOT, start, blocked, atomic
from .data import sha
from .density_data import packed, stream
from .density_fit import inputs
from .recipe_data import BATCH, STEPS, PHASE, audit
from .train import PAD

OUT=ROOT/'joint'
TAIL=STEPS-PHASE
SHORT=9600
LONG=32394
MODES=('repeat','narrow','broad','long')
SEEDS=(29,41)


def schedules(seed,n,source,goal,t):
    if n%4 or len(t)!=TAIL or goal!=source+n:
        raise ValueError('layout')
    # Recreate the two RNG states independently of the exposure schedule length.
    def draw(rows,total,salt):
        g=torch.Generator().manual_seed(200000+salt+seed)
        return rows[stream(len(rows),total,g)]
    def subset(size,salt):
        return torch.randperm(size,generator=torch.Generator().manual_seed(300000+salt+seed))[:size//4]
    c=torch.arange(n)+source
    h=torch.arange(3*n)+goal
    u,v=c[subset(n,0)],h[subset(3*n,100)]
    def mix(a,b,steps):
        count=steps-TAIL
        x=draw(a,count*8,200).view(count,8)
        y=draw(b,count*24,300).view(count,24)
        return torch.cat((torch.cat((x,y),1),t))
    broad=mix(c,h,SHORT)
    long=mix(c,h,LONG)
    if not torch.equal(broad[:-TAIL],long[:SHORT-TAIL]):
        raise ValueError('extended prefix')
    repeat=draw(c,(SHORT-TAIL)*BATCH,200).view(-1,BATCH)
    return dict(repeat=torch.cat((repeat,t)),narrow=mix(u,v,SHORT),broad=broad,long=long)


def prepare(seed):
    start()
    OUT.mkdir(exist_ok=True)
    path=OUT/f'{seed}.pt'
    if path.exists() or seed not in SEEDS:
        raise ValueError('preserve data or invalid seed')
    meta,bundle=inputs(seed,'cpu')
    old=bundle['data']
    d=bundle['draws']
    n=31884
    count=223421
    action=old[:count]
    source=old[count+27358+26271:count+27358+26271+n]
    # Rebuild H using its saved prefix of row indices and an independent
    # shuffle of all still unused rows. Reproduce the first 31,884 blocks.
    prefix=bundle['h_rows']
    keep=torch.ones(count,dtype=torch.bool)
    keep[prefix]=False
    perm=torch.randperm(count,generator=torch.Generator().manual_seed(400000+seed))
    order=torch.cat((prefix,perm[keep[perm]]))
    if order.unique().numel()!=count or len(order)!=count:
        raise ValueError('row repetition')
    # packed() uses a permutation, invert it to impose the frozen prefix.
    gen=torch.Generator().manual_seed(500000+seed)
    ix=torch.randperm(count,generator=gen)
    permuted=torch.empty_like(order)
    permuted[ix]=order
    gen.manual_seed(500000+seed)
    h,indices=packed(action[permuted],3*n,gen)
    h_rows=permuted[indices]
    if not h[:n].equal(old[-n:]) or not h_rows[:len(prefix)].equal(prefix):
        raise ValueError('E19 H drift')
    if h[:,0].eq(PAD).any() or source[:,0].eq(PAD).any():
        raise ValueError('padding in dense stream')
    data=torch.cat([action,source,h])
    ids=schedules(seed,n,count,count+n,d['T'][PHASE:])
    panels=bundle['panels']
    lengths=data[:,0].ne(PAD).sum(-1)
    stats={}
    for mode,x in ids.items():
        if blocked():
            raise SystemExit('stopped')
        first,tail=x[:-TAIL],x[-TAIL:]
        a,b=audit(data,first),audit(data,tail)
        unique=first.unique()
        us=int((unique<count+n).sum())
        uh=len(unique)-us
        factor=4 if mode=='narrow' else 1
        if (first.min()<count or not lengths[first].eq(512).all() or
            a['targets']!=first.numel()*512 or b!=meta['draws']['T'][1] or
            us!=n//factor or uh!=(0 if mode=='repeat' else 3*n//factor)):
            raise ValueError('exposure mismatch')
        stats[mode]=[dict(a,source_blocks=us,goal_blocks=uh),b]
    if blocked():
        raise SystemExit('stopped')
    tmp=path.with_suffix('.tmp')
    torch.save(dict(data=data,draws=ids,panels=panels,h_rows=h_rows),tmp)
    os.replace(tmp,path)
    info=dict(seed=seed,sha256=sha(path.read_bytes()),source=meta['sha256'],alphabet=meta['alphabet'],
              h_rows=len(h_rows),h_order=sha(h_rows.numpy().tobytes()),draws=stats)
    atomic(path.with_suffix('.json'),json.dumps(info,indent=2))
    print(seed,info['sha256'],info['h_rows'],[(k,x[0]['unique'],x[0]['targets']) for k,x in stats.items()])


if __name__=='__main__':
    for seed in SEEDS:
        prepare(seed)
