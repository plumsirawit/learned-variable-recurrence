"""E50. Count complete new blocks and estimate reuse of 32-position text at all offsets."""
import json
import numpy as np
import torch

from .control import start,blocked,atomic
from .data import sha
from .definition_pool import audit,OUT as DEF,KERNEL
from .disjoint import ACTIONS,BLOCKS,exclude,packed
from .joint_fit import inputs
from .recipe_data import PHASE,BATCH
from .subterms import OUT,SOURCE,load,inventory
from .tail_supply import blocks

N=32


def windows(rows):
    # Compare every offset inside a 512-position block. A repeated header at
    # different offsets should still be counted as repeated text.
    rng=np.random.default_rng(20261220)
    weights=rng.bit_generator.random_raw(N)
    if rows.ndim!=2 or rows.shape[1]!=512:
        raise ValueError('expected 512-column matrix')
    out=np.empty((len(rows),513-N),dtype=np.uint64)
    for i in range(0,len(rows),2048):
        if blocked():
            raise SystemExit('paused')
        chunk=rows[i:i+2048].numpy().astype(np.uint64)
        np.matmul(np.lib.stride_tricks.sliding_window_view(chunk,N,axis=1),weights,
                  out=out[i:i+len(chunk)])
    return out.reshape(-1)


def old_rows(seed,steps):
    d=audit().unfold(0,513,512)[:,:512]
    m=load(KERNEL/'pool.json',SOURCE)
    if sha((KERNEL/'pool.pt').read_bytes())!=m['data_sha']:
        raise ValueError('kernel identity')
    k=torch.load(KERNEL/'pool.pt',weights_only=True,map_location='cpu')
    ids=load(KERNEL/'blocks.json',m['index_sha'])
    k=k.unfold(0,513,512)[ids,:512]
    meta,b=inputs(seed,'cpu')
    src=b['data'][ACTIONS:ACTIONS+BLOCKS,0]
    x=b['data'][:ACTIONS]
    gen=torch.Generator().manual_seed(20261220+seed)
    tail=torch.randint(ACTIONS,(PHASE+steps,BATCH),generator=gen)[PHASE:]
    if not b['draws']['broad'][-3200:].equal(tail[:3200]):
        raise ValueError('wrong stream')
    valid,info=exclude(x,tail)
    h,_=packed(x[valid],(info['available']-1)//512,torch.Generator().manual_seed(700000+seed))
    result=torch.cat([k,d,src,h[:,0]])
    reference=load(DEF/'tails.json')[str(seed)][str(steps)]
    if result.numel()!=reference['positions'] or sha(valid.numpy().tobytes())!=reference['eligible_sha']:
        raise ValueError('reconstruction drift')
    return result


def fresh():
    m=load(OUT/'pool.json')
    if (m['parent']!=SOURCE or m['source']!=sha((OUT/'all.json').read_bytes()) or
        m['sha256']!=sha((OUT/'pool.pt').read_bytes())):
        raise ValueError('pool identity')
    s=torch.load(OUT/'pool.pt',weights_only=True,map_location='cpu')
    ids=load(OUT/'blocks.json',m['blocks_sha'])
    x=s.unfold(0,513,512)[ids,:512]
    if x.numel()!=m['dense'] or len(blocks(x))!=len(x):
        raise ValueError('duplicate blocks')
    return x


def main():
    start()
    src=old_rows(29,12000)
    x=fresh()
    shared=len(blocks(src)&blocks(x))
    print('positions',src.numel(),x.numel(),'shared blocks',shared,flush=True)
    ref=np.unique(windows(src))
    cur,counts=np.unique(windows(x),return_counts=True)
    mask=np.isin(cur,ref,assume_unique=True)
    summary=dict(seed=29,steps=12000,base=src.numel(),new=x.numel(),common512=shared,
                 combined=src.numel()+x.numel()-512*shared,prior32=len(ref),all32=int(counts.sum()),
                 distinct32=len(cur),shared32=int(mask.sum()),reused32=int(counts[mask].sum()),
                 new32=len(cur)-int(mask.sum()),singletons=int((counts==1).sum()))
    print(summary)
    atomic(OUT/'overlap.json',json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
