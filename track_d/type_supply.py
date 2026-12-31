"""E49. Swap only the contextual prefix on the frozen E46 schedule."""
import json
import sys
import torch
from .chars import read as alphabet
from .context_adapt import BIND as BASE,inputs as original
from .context_supply import SEEDS,INPUTS,HUMAN,INV,load,POOL,VISIBLE
from .control import start,blocked,atomic
from .data import sha
from .policy_fit import validate
from .restarts import digest
from .train import PAD
from .type_context import OUT,ARMS

TEXT='a42f4a7b698504b004498cb11d926d933998a2b8dfe4aa7be803a4c4e75cad34'


def make():
    start()
    if (OUT/'data.pt').exists():
        raise ValueError('existing bundle')
    a=alphabet()
    original_meta,bundle,_=original(SEEDS[0])
    g=bundle['G']
    records=load(OUT/'text.json',TEXT)['train']
    ids=[v['i'] for v in records]
    if ids!=[v['i'] for v in load(VISIBLE/'inputs.json',INPUTS)] or len(set(ids))!=len(ids):
        raise ValueError('changed order')
    e37=validate()
    pairs=load(POOL/'pairs-16384.json',e37['audit']['pairs'])
    rows=load(HUMAN/'sources.json',INV)
    lookup={v['i']:v for v in records}
    labels=[(rows[i]['goal'],rows[i]['action']) for i in ids]
    examples=list(records)
    for x in pairs:
        i=x['i']
        if i in lookup:
            r=load(POOL/f'{i}.json')
            for j in x['pos']:
                examples.append(lookup[i])
                labels.append((rows[i]['goal'],r['actions'][j]))
    if len(labels)!=len(g):
        raise ValueError('unmatched data')
    data={k:torch.full_like(g,PAD) for k in ARMS}
    for v in data.values():
        v[:,1].fill_(-100)
    for i,((goal,target),z) in enumerate(zip(labels,examples,strict=True)):
        if blocked():
            raise SystemExit('paused')
        gx,gy=a.example(goal,target)
        if (gx!=g[i,0,:len(gx)].tolist() or gy!=g[i,1,:len(gy)].tolist()
            or not g[i,0,len(gx):].eq(PAD).all() or not g[i,1,len(gy):].eq(-100).all()):
            raise ValueError('mismatched label')
        for k,ctx in zip(ARMS,z['ctx'],strict=True):
            x,y=a.example(ctx+goal,target)
            if x[-len(gx):]!=gx or y!=[-100]*len(a.encode(ctx))+gy:
                raise ValueError('changed suffix')
            data[k][i,:,:len(x)]=torch.tensor([x,y],dtype=g.dtype)
    u,v=data.values()
    if not torch.equal(u[:,1],v[:,1]) or not torch.equal(u[:,0].eq(PAD),v[:,0].eq(PAD)):
        raise ValueError('unequal lengths')
    exposure={}
    draws={}
    for seed in SEEDS:
        _,_,ix=original(seed)
        old=original_meta['exposure'][str(seed)]
        counts=u[:,1].ne(-100).sum(1)[ix]
        draws[seed]=ix
        if int(counts.sum())!=old['targets'] or int(counts[:,:28].sum())!=old['human']:
            raise ValueError('target mismatch')
        exposure[seed]=dict(old,nonpad=int(u[:,0].ne(PAD).sum(1)[ix].sum()),
                            changed=int(u[:,0].ne(v[:,0]).sum(1)[ix].sum()))
    tmp=OUT/'data.tmp'
    torch.save(dict(data=data,draws=draws),tmp)
    tmp.replace(OUT/'data.pt')
    meta=dict(parent=BASE,text=TEXT,exposure=exposure,sha256=sha((OUT/'data.pt').read_bytes()),
              alphabet=original_meta['alphabet'])
    atomic(OUT/'data.json',json.dumps(meta,indent=2))
    print(exposure,sha((OUT/'data.json').read_bytes()))


if __name__=='__main__':
    make()
