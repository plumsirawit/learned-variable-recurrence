"""E37 fixed matched schedules, with no proof-evaluation inputs."""
from collections import Counter
import json
import sys
import torch

from .chars import read as alphabet
from .control import ROOT,start,atomic,blocked
from .data import sha
from .density_data import stream
from .gpu_fit import pack
from .local_supply import OUT as POOL,HUMAN,INV,V2,load
from .prefix_rank import SEEDS
from .recipe_data import fixed
from .restarts import digest
from .supply_confirm import exclusions,prompt

OUT=ROOT/'local-policy'
MODES=('S','H','V','P')
STEPS=512


def schedules(seed,n,triples,steps=STEPS):
    gen=torch.Generator().manual_seed(371000+seed)
    v2=torch.randint(n,(steps,24),generator=gen)
    sites=stream(len(triples),steps*8,gen)
    pick=[]
    for i in sites.tolist():
        h,pos,neg=triples[i]
        pick.append([h,pos[int(torch.randint(len(pos),(),generator=gen))],
                       neg[int(torch.randint(len(neg),(),generator=gen))]])
    human,yes,no=torch.tensor(pick).view(steps,8,3).unbind(2)
    draws={k:torch.cat((v2[:,:16],mid,no),1) for k,mid in
           zip(MODES,(v2[:,16:],human,yes,yes),strict=True)}
    return sites,draws


def prepare(n):
    start()
    if n not in (2048,16384):
        raise ValueError('unsupported')
    alpha=alphabet()
    forbidden=exclusions(alpha)
    audit=load(POOL/f'audit-{n}.json')
    if (audit['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()) or
        audit['source']!=load(POOL/f'summary-{n}.json')['digest']):
        raise ValueError('identity drift')
    pairs=load(POOL/f'pairs-{n}.json',audit['pairs'])
    source=load(HUMAN/'sources.json',INV)
    inventory=[load(POOL/f'{i}.json') for i in range(n)]
    if digest(inventory)!=audit['source']:
        raise ValueError('supply mismatch')
    manifest=load(ROOT/'data-v2/trace_manifest.json',V2)
    raw=load(ROOT/'data-v2/pairs.json',manifest['pairs_sha256'])
    records=[]
    index={}
    counts=Counter()
    for i,(g,a) in enumerate(raw):
        if i%2048==0 and blocked():
            raise SystemExit('paused')
        ex=alpha.example(g,a)
        if ex is None:
            continue
        counts['v2']+=1
        if tuple(ex[0][:len(ex[0])-len(alpha.encode(a))-1]) in forbidden:
            counts['excluded']+=1
            continue
        index[g,a]=len(records)
        records.append(ex)
    if counts['v2']!=223421:
        raise ValueError('wrong action corpus')
    size=len(records)
    identities=[]
    triples=[]
    paths=set()
    seen=set()
    for item in pairs:
        if blocked():
            raise SystemExit('stopped')
        i=item['i']
        rec,row=inventory[i],source[i]
        goal,action=row['goal'],row['action']
        h=prompt(alpha,goal)
        if rec['source']!=digest(row) or h in forbidden or h in seen:
            raise ValueError('ineligible or duplicate prompt')
        seen.add(h)
        if (goal,action) not in index:
            counts['no_compatible_human']+=1
            continue
        triple=[index[goal,action]]
        for k,status in [('pos','verified'),('neg','lean_error')]:
            ids=[]
            for j in item[k]:
                s=rec['slots'][j]
                cold=load(POOL/'checks'/(s+'.json'))
                if (j<2 or rec['verdicts'][j]!=status or cold['key']!=s or cold['first']['why']!=status):
                    raise ValueError('label drift')
                if k=='pos':
                    suffix=load(POOL/'suffix'/(s+'.json'))
                    if suffix['result']['why']!='verified' or cold['again']['why']!='verified':
                        raise ValueError('replay disagreement')
                    counts['same_human']+=action==rec['actions'][j]
                ids.append(len(records))
                records.append(alpha.example(goal,rec['actions'][j]))
            if not ids:
                raise ValueError('missing pair')
            counts[k]+=len(ids)
            triple.append(ids)
        triples.append(triple)
        paths.add(row['file'])
        identities.append(i)
    counts.update(files=len(paths),sites=len(triples),general=size)
    print(n,counts,flush=True)
    if n==16384 and (len(paths)<50 or len(triples)<400):
        raise SystemExit('stop at low yield')
    if n==2048:
        return
    OUT.mkdir(exist_ok=True)
    data=fixed(pack(records)[0])
    del records
    draws={}
    exposure={}
    targets=data[:,1].ne(-100).sum(1)
    for seed in SEEDS:
        sites,arms=schedules(seed,size,triples)
        if sites.unique().numel()!=len(triples):
            raise ValueError('missing sites')
        draws[seed]=arms
        exposure[seed]={}
        for k,v in arms.items():
            exposure[seed][k]=dict(schedule=sha(v.numpy().tobytes()),targets=int(targets[v[:,:24]].sum()),
                                  neg=int(targets[v[:,24:]].sum()),unique=v.unique().numel())
    if (OUT/'data.pt').exists():
        raise ValueError('preserve existing')
    tmp=OUT/'data.tmp'
    torch.save(dict(data=data,draws=draws),tmp)
    tmp.replace(OUT/'data.pt')
    meta=dict(sha256=sha((OUT/'data.pt').read_bytes()),manifest=V2,inventory=INV,audit=audit,
              counts=counts,identities=digest(identities),exposure=exposure)
    atomic(OUT/'data.json',json.dumps(meta,indent=2))
    print(meta['sha256'],exposure,flush=True)


if __name__=='__main__':
    prepare(int(sys.argv[1]))
