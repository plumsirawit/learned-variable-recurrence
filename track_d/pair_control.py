"""E40. Train a fixed linear control independently of the sealed proof outcomes."""
import json
import sys
import time
import torch
from lvr.leanlex import lex
from .chars import read as alphabet
from .control import start,blocked,atomic,ROOT
from .data import sha
from .lexical_rank import pieces,grams,overlap
from .local_supply import HUMAN,INV,V2,OUT as POOL,load
from .policy_data import OUT as E37
from .policy_score import PANELS,SLATE_SHA
from .restarts import digest

OUT=ROOT/'pair-control'
DIMS={'prior':6,'linear':12}


def features(goal,acts):
    contexts=[]
    for context in (goal.rsplit('⊢',1)[-1],goal):
        words={s for k,s in lex(context) if k=='ID'}
        contexts.append((words,{s.split('.')[-1] for s in words},set().union(*map(pieces,words)),grams(context)))
    result=[]
    for j,t in enumerate(acts):
        if not t:
            result.append(None)
            continue
        if not t.startswith('simp [') or not t.endswith(']') or ', ' in t:
            raise ValueError('expected single name')
        n=t[6:-1]
        f=[j/7,1/(j+1),min(len(n),64)/64,int('.' in n),min(n.count('_'),8)/8,int("'" in n)]
        for words,leaves,tokens,ch in contexts:
            f.extend([int(n in words or n.split('.')[-1] in leaves),
                      overlap(pieces(n),tokens),overlap(grams(n),ch)])
        result.append(f)
    return result


def pairs(meta):
    rows=load(HUMAN/'sources.json',INV)
    audit=load(POOL/'audit-16384.json')
    if meta['audit']!=audit or meta['inventory']!=INV or meta['manifest']!=V2:
        raise ValueError('training manifest')
    a=alphabet()
    seen=[]
    x,w=[],[]
    for rec in load(POOL/'pairs-16384.json',audit['pairs']):
        if blocked():
            raise SystemExit('stopped')
        i=rec['i']
        row=rows[i]
        if a.example(row['goal'],row['action']) is None:
            continue
        data=load(POOL/f'{i}.json')
        if data['source']!=digest(row) or data['i']!=i:
            raise ValueError('site drift')
        feats=features(row['goal'],data['actions'][2:])
        seen.append(i)
        for p in rec['pos']:
            for n in rec['neg']:
                if min(p,n)<2 or data['verdicts'][p]!='verified' or data['verdicts'][n]!='lean_error':
                    raise ValueError('pair drift')
                x.append([a-b for a,b in zip(feats[p-2],feats[n-2],strict=True)])
                w.append(1/(len(rec['pos'])*len(rec['neg'])))
    if digest(seen)!=meta['identities'] or len(seen)!=meta['counts']['sites'] or abs(sum(w)-len(seen))>1e-6:
        raise ValueError('site eligibility changed')
    return torch.tensor(x,dtype=torch.double),torch.tensor(w,dtype=torch.double)/len(seen)


def fit(x,w):
    b=torch.zeros(x.shape[1],dtype=torch.double,requires_grad=True)
    opt=torch.optim.LBFGS([b],max_iter=100,line_search_fn='strong_wolfe')
    def loss():
        return (w*torch.nn.functional.softplus(-(x@b))).sum()
    def update():
        if blocked():
            raise SystemExit('stopped')
        opt.zero_grad()
        value=loss()+.001*b.square().sum()
        value.backward()
        return value
    opt.step(update)
    update()
    if not torch.isfinite(b).all() or not torch.isfinite(b.grad).all():
        raise ValueError('unstable fit')
    with torch.no_grad():
        margin=x@b
        return dict(coef=b.tolist(),loss=loss().item(),grad=b.grad.norm().item(),
                    accuracy=(w*((margin>0).double()+.5*(margin==0))).sum().item())


def rank(fs,b):
    return sorted(range(8),key=lambda j:-sum(u*v for u,v in zip(fs[j],b)) if fs[j] else float('inf'))


def train():
    start()
    OUT.mkdir(exist_ok=True)
    meta=load(E37/'data.json')
    data=load(E37/'slates.json',SLATE_SHA)
    source=digest(meta,SLATE_SHA)
    t=time.process_time()
    x,w=pairs(meta)
    fits={k:fit(x[:,:n],w) for k,n in DIMS.items()}
    result=dict(source=source,sites=meta['counts']['sites'],pairs=len(w),fits=fits,
                fit_cpu=time.process_time()-t,panels={})
    for p in PANELS:
        t=time.process_time()
        orders={k:[] for k in DIMS}
        for item in data[p]['info']:
            if blocked():
                raise SystemExit('paused')
            fs=features(item['goal'],item['acts'])
            for k in DIMS:
                orders[k].append(rank(fs,fits[k]['coef']))
        result['panels'][p]=dict(orders=orders,cpu_s=time.process_time()-t)
    path=OUT/'frozen.json'
    if path.exists():
        raise ValueError('orders already frozen')
    atomic(path,json.dumps(result))
    print(result['sites'],len(w),fits,sha(path.read_bytes()))


def readout():
    from .policy_report import references,inputs,contrast,panel,prepare,order,lexical,summarize
    start()
    old=load(E37/'results.json')
    frozen=load(OUT/'frozen.json')
    if frozen['source']!=digest(load(E37/'data.json'),SLATE_SHA):
        raise ValueError('changed source')
    models=inputs()
    data=load(E37/'slates.json',SLATE_SHA)
    results={}
    for p in PANELS:
        info=data[p]['info']
        rows=prepare()[0] if p=='new' else panel(p)
        sites={i:r for i,(r,q) in enumerate(rows)}
        base,recs,counts,_=references(p,rows,info)
        orders=dict(frozen['panels'][p]['orders'])
        orders['exact']=[lexical(r,q)[1]['exact'] for r,q in rows]
        for k,v in models.items():
            if k.split('-')[-1] in ('S','P'):
                orders[k]=order(info,v['panels'][p]['values'])
        events={}
        sub=results[p]=dict(n=len(sites),curves={},diffs={})
        for k,idx in orders.items():
            if len(idx)!=len(rows) or any(sorted(seq)!=list(range(8)) for seq in idx):
                raise ValueError('permutation changed')
            curve,success=summarize(idx,recs,base)
            if k not in DIMS and curve!=old['panels'][p]['curves'][k]:
                raise ValueError('E37 control changed')
            sub['curves'][k]=curve
            events[k]=success[0]
        for k,v in events.items():
            if k!='linear':
                sub['diffs'][k]=contrast(sites,events['linear'],v,base)
        print(p,{k:len(s) for k,s in events.items()})
    atomic(OUT/'results.json',json.dumps(results,indent=2))


if __name__=='__main__':
    {'train':train,'report':readout}[sys.argv[1]]()
