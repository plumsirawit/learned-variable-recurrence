"""E46. Paired exposure of existing human and verified labels, with or without earlier names."""
import json
import torch
from .chars import read as alphabet
from .control import ROOT,start,blocked,atomic
from .data import sha
from .density_data import stream
from .gpu_fit import pack
from .local_supply import OUT as POOL,HUMAN,INV,V2,load
from .policy_data import SEEDS
from .policy_fit import validate
from .recipe_data import fixed
from .restarts import digest
from .supply_confirm import exclusions,prompt
from .train import PAD
from .visible_names import OUT as VISIBLE

OUT=ROOT/'context-generation'
INPUTS='381fd5ace8cc85a816b00c58fbe3c8a840fb992d3fb456793f9bd22f138058ce'
STEPS=1536
ARMS=('G','L')


def schedule(seed,n,sets,steps=STEPS):
    g=torch.Generator().manual_seed(460000+seed)
    h=stream(n,steps*28,g).view(steps,28)
    i=stream(len(sets),steps*4,g)
    alt=torch.tensor([sets[k][int(torch.randint(len(sets[k]),(),generator=g))] for k in i.tolist()])
    return torch.cat([h,alt.view(steps,4)],dim=1)


def paired(alpha,g,a,ctx):
    x=alpha.example(g,a)
    y=alpha.example(ctx+g,a)
    if x is None or y is None or x[0]!=y[0][-len(x[0]):] or y[1]!=[-100]*len(alpha.encode(ctx))+x[1]:
        raise ValueError('context changed visible goal or action labels')
    return x,y


def prepare():
    start()
    OUT.mkdir(exist_ok=True)
    e37=validate()
    rows=load(HUMAN/'sources.json',INV)
    inventory=load(VISIBLE/'inputs.json',INPUTS)
    pairs=load(POOL/'pairs-16384.json',e37['audit']['pairs'])
    manifest=load(ROOT/'data-v2/trace_manifest.json',V2)
    targets=set(map(tuple,load(ROOT/'data-v2/pairs.json',manifest['pairs_sha256'])))
    a=alphabet()
    forbidden=exclusions(a)
    lookup={}
    seen=set()
    records=[]
    for item in inventory:
        if blocked():
            raise SystemExit('stopped')
        i=item['i']
        g,t=rows[i]['goal'],rows[i]['action']
        h=prompt(a,g)
        if h in seen or h in forbidden or (g,t) not in targets:
            raise ValueError('eligibility drift')
        seen.add(h)
        lookup[i]=item['contexts']['mixed']
        records.append(paired(a,g,t,lookup[i]))
    n=len(records)
    ids=[]
    opts=[]
    for item in pairs:
        i=item['i']
        if i not in lookup:
            continue
        rec=load(POOL/f'{i}.json')
        ids.append(i)
        choices=[]
        for j in item['pos']:
            if blocked():
                raise SystemExit('stopped')
            s=rec['slots'][j]
            check=load(POOL/'checks'/(s+'.json'))
            if (rec['source']!=digest(rows[i]) or check['key']!=s or
                any(check[z]['why']!='verified' for z in ('first','again')) or
                load(POOL/'suffix'/(s+'.json'))['result']['why']!='verified'):
                raise ValueError('positive label drift')
            choices.append(len(records))
            records.append(paired(a,rows[i]['goal'],rec['actions'][j],lookup[i]))
        opts.append(choices)
    if n!=14439 or digest(ids)!=e37['identities'] or len(records)!=n+1074:
        raise ValueError('site mismatch')
    bundle={tag:fixed(pack(ex)[0]) for tag,ex in zip(ARMS,zip(*records),strict=True)}
    del records
    draws={}
    exposure={}
    actual={tag:x[:,0].ne(PAD).sum(dim=1) for tag,x in bundle.items()}
    labels=bundle['G'][:,1].ne(-100).sum(1)
    for seed in SEEDS:
        if blocked():
            raise SystemExit('stopped')
        index=draws[seed]=schedule(seed,n,opts)
        exposure[seed]=dict(schedule=sha(index.numpy().tobytes()),targets=int(labels[index].sum()),
            human=int(labels[index[:,:28]].sum()),verified=int(labels[index[:,28:]].sum()),
            unique=int(index.unique().numel()),nonpad={k:int(v[index].sum()) for k,v in actual.items()})
    if (OUT/'data.pt').exists():
        raise ValueError('preserve original')
    tmp=OUT/'data.tmp'
    torch.save(dict(data=bundle,draws=draws),tmp)
    tmp.replace(OUT/'data.pt')
    meta=dict(source=INPUTS,v2=V2,inventory=INV,verified=e37['audit']['pairs'],alphabet=e37['audit']['alphabet'],
              steps=STEPS,sha256=sha((OUT/'data.pt').read_bytes()),exposure=exposure)
    atomic(OUT/'data.json',json.dumps(meta,indent=2))
    print(meta)


if __name__=='__main__':
    prepare()
