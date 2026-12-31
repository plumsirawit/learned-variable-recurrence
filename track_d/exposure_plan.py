"""E53. Equal exposure, nested distinct pools, same independently screened E31b tails."""
import json
import sys
import torch
from .control import ROOT,start,atomic,blocked
from .data import sha
from .definition_pool import audit as definitions,OUT as DEF
from .disjoint import ACTIONS,BLOCKS,exclude,packed,SEEDS
from .joint_fit import inputs as reference
from .kernel_plan import K_SHA,INDEX,K,load
from .pilot_projection import DENSE,ACTION
from .recipe_data import PHASE,BATCH,audit
from .subterm_overlap import fresh
from .subterms import OUT as SUB
from .tail_supply import blocks

OUT=ROOT/'exposure'
WIDTHS=dict(source=10,human=4,definitions=1,kernel=5,obligations=12)
ARMS=('compact','broad')


def causal(rows):
    if rows.ndim!=2 or rows.shape[1]!=513:
        raise ValueError('need shifted labels')
    return torch.stack([rows[:,:512],rows[:,1:]],1)


def materials():
    d=definitions().unfold(0,513,512)
    if sha((K/'pool.pt').read_bytes())!=K_SHA:
        raise ValueError('kernel content')
    k=torch.load(K/'pool.pt',weights_only=True,map_location='cpu')
    k=k.unfold(0,513,512)[load(K/'blocks.json',INDEX)]
    x=fresh()
    m=load(SUB/'pool.json')
    raw=torch.load(SUB/'pool.pt',weights_only=True,map_location='cpu')
    s=raw.unfold(0,513,512)[load(SUB/'blocks.json',m['blocks_sha'])]
    if not s[:,:512].equal(x) or (len(d),len(k),len(s))!=(6285,86612,264988):
        raise ValueError('corpus mismatch')
    return causal(d),causal(k),causal(s)


def tail_rows(seed,b):
    g=torch.Generator().manual_seed(20261220+seed)
    tail=torch.randint(ACTIONS,(PHASE+ACTION,BATCH),generator=g)[PHASE:]
    x=b['data'][:ACTIONS]
    expected=load(DEF/'tails.json')[str(seed)][str(ACTION)]
    valid,stats=exclude(x,tail)
    if (sha(tail.numpy().tobytes())!=expected['ids_sha'] or
        sha(valid.numpy().tobytes())!=expected['eligible_sha'] or
        not tail[:3200].equal(b['draws']['broad'][-3200:])):
        raise ValueError('tail mismatch')
    h,order=packed(x[valid],(stats['available']-1)//512,torch.Generator().manual_seed(700000+seed))
    if len(h)!=expected['packed'] or torch.isin(valid[order],tail.unique()).any():
        raise ValueError('human stream drift')
    return tail,h,stats


def cycle(pool,n,g):
    if not 0<len(pool)<=n:
        raise ValueError('invalid repeat')
    parts=[pool]
    for _ in range((n-1)//len(pool)):
        parts.append(pool[torch.randperm(len(pool),generator=g)])
    return torch.cat(parts)[:n]


def component(start_idx,length,n,seed):
    if min(n,length)<4:
        raise ValueError('too few blocks')
    g=torch.Generator().manual_seed(seed)
    full=torch.randperm(length,generator=g)[:n]+start_idx
    return {arm:cycle(full[:len(full)//4] if arm=='compact' else full,n,g) for arm in ARMS}


def schedule(sizes,tail,seed):
    if list(sizes)!=list(WIDTHS) or sum(WIDTHS.values())!=BATCH:
        raise ValueError('component order')
    offset=ACTIONS
    rows={a:[] for a in ARMS}
    info={a:{} for a in ARMS}
    for j,(name,width) in enumerate(WIDTHS.items()):
        draws=component(offset,sizes[name],DENSE*width,530000+100*seed+j)
        for a,z in draws.items():
            rows[a].append(z.view(DENSE,width))
            n=z.unique().numel()
            info[a][name]=dict(unique=n,distinct=n*512,positions=z.numel()*512,passes=z.numel()/n)
        offset+=sizes[name]
    ids={a:torch.cat([torch.cat(rows[a],1),tail]) for a in ARMS}
    return ids,info


def build(seed,raw):
    if blocked():
        raise SystemExit('paused')
    path=OUT/f'{seed}.pt'
    if path.exists():
        raise ValueError('preserve source')
    prior,b=reference(seed,'cpu')
    tail,h,stats=tail_rows(seed,b)
    c=b['data'][ACTIONS:ACTIONS+BLOCKS]
    d,k,s=raw
    seen=set()
    for part in (c,h,d,k):
        seen.update(blocks(part[:,0]))
    if len(seen)!=len(c)+len(h)+len(d)+len(k):
        raise ValueError('unresolved duplicates')
    keep=[i for i,v in enumerate(s[:,0].numpy()) if v.tobytes() not in seen]
    if len(keep)<DENSE*WIDTHS['obligations']:
        raise ValueError('insufficient supply')
    parts=[c,h,d,k,s[keep]]
    sizes=dict(zip(WIDTHS,map(len,parts),strict=True))
    ids,info=schedule(sizes,tail,seed)
    joined=torch.cat([b['data'][:ACTIONS],*parts])
    exposure={}
    for arm,z in ids.items():
        a,t=audit(joined,z[:DENSE]),audit(joined,z[DENSE:])
        if (a['targets']!=DENSE*BATCH*512 or a['nonpad']!=a['targets'] or
            a['unique']!=sum(v['unique'] for v in info[arm].values()) or blocked()):
            raise ValueError('invalid dense stream')
        exposure[arm]=[a,t]
    tmp=path.with_suffix('.tmp')
    torch.save(dict(data=joined,draws=ids,panels=b['panels']),tmp)
    tmp.replace(path)
    m=dict(seed=seed,alphabet=prior['alphabet'],prior=prior['sha256'],sha256=sha(path.read_bytes()),
           sources={p.name:sha((p/f).read_bytes()) for p,f in [(K,'pool.json'),(SUB,'pool.json'),(DEF,'audit.json')]},
           sizes=sizes,components=info,prompts=stats,draws=exposure)
    atomic(path.with_suffix('.json'),json.dumps(m,indent=2))
    print(seed,m['sha256'],sizes,exposure,flush=True)


if __name__=='__main__':
    start()
    OUT.mkdir(exist_ok=True)
    raw=materials()
    for seed in SEEDS:
        build(seed,raw)
