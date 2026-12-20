"""E56. Estimate source volume, retaining zero-yield files within each subject."""
from collections import Counter
import json
import random
import re
import torch

from .chars import read as alphabet
from .control import ROOT,SHARED,start,blocked,atomic
from .data import sha,norm,overlap_index
from .tau_order import OUT,DEST as ORDER,HEADER,uncomment
from .tau_screen import extract
from .tau_strata import DEST,SKIP,K,plan
from .train import END
from .valid import files


def read(path):
    return json.loads(path.read_bytes())


def known(c):
    meta=read(ROOT/'rich/summary.json')
    src=ROOT/'rich/pools.pt'
    if sha(src.read_bytes())!=meta['pools_sha'] or sha((ROOT/'alphabet.json').read_bytes())!=meta['alphabet']:
        raise ValueError('prior pool drift')
    ids=torch.load(src,map_location='cpu',weights_only=True)['lang'].tolist()
    seen=set()
    pos=0
    for i,j in enumerate(ids):
        if j!=END:
            continue
        if blocked():
            raise SystemExit('paused')
        text=c.decode(ids[pos:i])
        pos=i+1
        m=HEADER.match(text)
        if not m:
            raise ValueError('header drift')
        seen.add(sha(norm(text[m.end():].partition(':=')[0]).encode()))
    for item in read(ORDER/'screen.json')['rows']+list(read(OUT.parent/'tau-closure/screen.json')['entries'].values()):
        seen.update(item['statements'])
    return seen


def estimate(table,groups,n=2000):
    rng=random.Random(5601)
    def tally(rows,leaf):
        return sum(i['positions'] for i in rows if not leaf or not i['dependencies'])
    def total(by_subject,leaf):
        return round(sum(groups[s]['n']*tally(rows,leaf)/K for s,rows in by_subject.items()))
    draws=[[],[]]
    for j in range(n):
        if j%100==0 and blocked():
            raise SystemExit('paused')
        sub={s:rng.choices(records,k=K) for s,records in table.items()}
        for leaf in (0,1):
            draws[leaf].append(total(sub,leaf))
    return [dict(estimated=total(table,i),lower=sorted(v)[n//40],upper=sorted(v)[-n//40-1]) for i,v in enumerate(draws)]


def main():
    start()
    inventory=read(DEST/'inventory.json')
    p=read(DEST/'plan.json')
    if plan()!=p or inventory['plan']!=sha((DEST/'plan.json').read_bytes()):
        raise ValueError('changed plan')
    source=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(source)!=read(ROOT/'data_summary.json')['dev_sha']:
        raise ValueError('development drift')
    dev=list(map(json.loads,source.splitlines()))
    paths=files()
    mini=[dict(goal=q.read_text().split('theorem '+q.stem,1)[1].rsplit(':=',1)[0]) for q in paths]
    overlap=overlap_index(dev+mini)
    labels={r['decl'] for r in dev}|{q.stem for q in paths}
    c=alphabet()
    seen=known(c)
    table={s:[] for s in p['groups']}
    counts=Counter()
    records=[]
    rows=iter(inventory['rows'])
    for s,g in p['groups'].items():
        for path,item in g['chosen'].items():
            if blocked():
                raise SystemExit('paused')
            r=next(rows)
            data=(OUT/(item['sha']+'.blob')).read_bytes()
            if ((s,path,item['sha'],item['size'],sha(data))!=(r['subject'],r['path'],r['blob'],len(data),r['sha256'])):
                raise ValueError('source drift')
            text=data.decode()
            rec=dict(path=path,sha256=r['sha256'],subject=s,dependencies=len(r['tau']),positions=0)
            names=None
            if r['flags'] or SKIP.search(text):
                why='inventory'
            elif isinstance(names:=extract(text),str):
                why=names
            elif any(k in labels or k.split('.')[-1] in labels or overlap(st) for k,st in names.items()):
                why='overlap'
            else:
                hashes=[sha(st.encode()) for st in names.values()]
                if len(hashes)!=len(r['headers']):
                    raise ValueError('header count')
                if seen.intersection(hashes) or len(set(hashes))!=len(hashes):
                    why='duplicate'
                else:
                    seen.update(hashes)
                    code='\n'.join(line.rstrip() for line in uncomment(text).splitlines()
                                   if line.strip() and not re.match(r'^(?:(?:public|private) )?(?:import|module)\b',line))
                    rec.update(statements=hashes,names=list(names),code=sha(code.encode()),positions=len(c.encode(code))+1)
                    why='dependent' if r['tau'] else 'leaf'
            rec.update(status=why)
            counts[why]+=1
            table[s].append(rec)
            records.append(rec)
    if next(rows,None) is not None:
        raise ValueError('excess rows')
    stats={s:dict(n=p['groups'][s]['n'],positions=sum(i['positions'] for i in l),
                  statements=sum(len(i.get('names',[])) for i in l),
                  leaves=sum(i['positions'] for i in l if not i['dependencies']),
                  modules=sum(i['positions']>0 for i in l)) for s,l in table.items()}
    result=dict(screen=counts,observed=stats,estimated=estimate(table,p['groups']),
                inventory=sha((DEST/'inventory.json').read_bytes()))
    print(result)
    atomic(DEST/'screen.json',json.dumps(dict(result,records=records),indent=2))


if __name__=='__main__':
    main()
