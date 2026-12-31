"""E51. Isolate dense representation by replacing only the E29b kernel rows."""
import json
import torch
from .control import ROOT,start,atomic,blocked
from .data import sha
from .kernel_fit import inputs as prior,SEEDS,SHORT,TAIL
from .recipe_data import audit
from .subterms import OUT as SOURCE,load
from .subterm_overlap import fresh
from .tail_supply import blocks

OUT=ROOT/'obligations'
N=86612
MODE='obligations'


def sample():
    m=load(SOURCE/'pool.json')
    overlap=load(SOURCE/'overlap.json')
    rows=fresh()
    if len(rows)<N or overlap['new']!=rows.numel() or not overlap['new32']:
        raise ValueError('insufficient new input')
    excluded=set()
    for seed in SEEDS:
        meta,b=prior(seed,'cpu')
        excluded.update(blocks(b['data'][b['draws']['expanded'][:-TAIL].unique(),0]))
        del meta,b
    allowed=torch.tensor([i for i,v in enumerate(rows.numpy()) if v.tobytes() not in excluded])
    print('candidates',len(rows),'shared',len(rows)-len(allowed),flush=True)
    if len(allowed)<N:
        raise ValueError('insufficient disjoint blocks')
    ix=allowed[torch.randperm(len(allowed),generator=torch.Generator().manual_seed(20261251))[:N]]
    keep=torch.tensor(load(SOURCE/'blocks.json',m['blocks_sha']))[ix]
    data=torch.load(SOURCE/'pool.pt',weights_only=True,map_location='cpu')
    z=data.unfold(0,513,512)[keep]
    if not torch.equal(z[:,:512],rows[ix]):
        raise ValueError('sample drift')
    return torch.stack([z[:,:-1],z[:,1:]],1),dict(
        alphabet=m['alphabet'],stream=m['sha256'],indices=sha(ix.numpy().tobytes()),
        inventory=sha((SOURCE/'pool.json').read_bytes()))


def build():
    start()
    OUT.mkdir(exist_ok=True)
    new,identity=sample()
    for seed in SEEDS:
        if blocked():
            raise SystemExit('paused')
        path=OUT/f'{seed}.pt'
        if path.exists():
            raise ValueError('preserve bundle')
        meta,old=prior(seed,'cpu')
        pos=meta['kstart']
        ids=old['draws']['expanded']
        x=old['data']
        if (len(x)!=pos+N or x[pos:].shape!=new.shape or x.dtype!=new.dtype or
            identity['alphabet']!=meta['alphabet'] or ids.shape!=(SHORT,32)):
            raise ValueError('bad substitution')
        dense=ids[:-TAIL]
        if (not dense.ge(pos).sum(1).eq(16).all() or ids[-TAIL:].max()>=pos or
            dense[dense>=pos].unique().numel()!=N):
            raise ValueError('schedule drift')
        existing=blocks(x[dense.unique(),0])
        if blocks(new[:,0])&existing or len(existing)!=182264:
            raise ValueError('shared blocks')
        x[pos:]=new
        counts=[audit(x,dense),audit(x,ids[-TAIL:])]
        if counts!=meta['draws']['expanded']:
            raise ValueError('changed schedule or label count')
        tmp=path.with_suffix('.tmp')
        torch.save(dict(data=x,draws={MODE:ids},panels=old['panels']),tmp)
        tmp.replace(path)
        info=dict(seed=seed,prior=meta['sha256'],draws={MODE:counts},sha256=sha(path.read_bytes()),**identity)
        atomic(path.with_suffix('.json'),json.dumps(info,indent=2))
        print(seed,info,flush=True)
        del old,x


def verify(seed):
    info=load(OUT/f'{seed}.json')
    meta,b=prior(seed,'cpu')
    path=OUT/f'{seed}.pt'
    if sha(path.read_bytes())!=info['sha256'] or info['prior']!=meta['sha256']:
        raise ValueError('source mismatch')
    data=torch.load(path,weights_only=True,map_location='cpu')
    pos=meta['kstart']
    if (not data['draws'][MODE].equal(b['draws']['expanded']) or
        not data['data'][:pos].equal(b['data'][:pos]) or info['draws'][MODE]!=meta['draws']['expanded']):
        raise ValueError('E29b mismatch')
    new,source=sample()
    if not new.equal(data['data'][pos:]) or not source.items()<=info.items():
        raise ValueError('replacement drift')
    if set(data['panels'])!=set(b['panels']) or any(not v.equal(b['panels'][k]) for k,v in data['panels'].items()):
        raise ValueError('calibration drift')
    atomic(OUT/f'{seed}-audit.json',json.dumps(dict(sha256=info['sha256'],slots=len(new))))
    print(seed,info['sha256'],len(new))


if __name__=='__main__':
    import sys
    start()
    if sys.argv[1]=='build':
        build()
    elif sys.argv[1]=='verify':
        for seed in SEEDS:
            verify(seed)
    else:
        raise ValueError('mode')
