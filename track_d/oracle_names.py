"""E48. Diagnostic human-premise interventions for likelihood only. Never export actions."""
from collections import Counter
import json
import sys

from .capacity_metrics import reference,score,arguments,identifiers
from .chars import read as alphabet
from .context_adapt import key
from .context_draws import PANELS,support,FROZEN,trials
from .control import ROOT,start,blocked,atomic
from .local_retrieval import panel,HEADER
from .restarts import digest,read
from .scale_eval import load
from .visible_names import insert,visible

OUT=ROOT/'oracle-names'


def intervention(a,goal,target,name,previous):
    want=set(arguments(target))
    missing=want-set(identifiers(visible(a,goal)))
    options=[n for n in previous if n in missing and insert(a,goal,[n],name)[1]]
    if not options:
        return {}
    result={'oracle':insert(a,goal,[options[0]],name)[0]}
    for n in options:
        for other in previous:
            if other in want or len(a.encode(other))!=len(a.encode(n)):
                continue
            control=insert(a,goal,[other],name)[0]
            if control:
                return dict(oracle=insert(a,goal,[n],name)[0],decoy=control)
    return result


def examples():
    a=alphabet()
    raw,_=support()
    sets={'local':[], 'matched':[], 'missed':[]}
    counts=Counter()
    for label in PANELS:
        rows=panel(label)
        refs=reference(rows)
        for (r,p),z,target in zip(rows,raw[label],refs,strict=True):
            if blocked():
                raise SystemExit('paused')
            g=r['goal']
            if z['site']!=digest(r,p) or z['goal']!=g:
                raise ValueError('panel mismatch')
            counts[label]+=1
            if not a.example(g,target):
                continue
            counts['eligible']+=1
            past=''.join(p.splitlines(keepends=True)[:r['decl_line']-1])
            previous=list(dict.fromkeys(reversed([m[1] for m in HEADER.finditer(past)])))
            ctx=intervention(a,g,target,r['decl'],previous)
            if not ctx:
                continue
            if 'decoy' in ctx and len(a.encode(ctx['decoy']))!=len(a.encode(ctx['oracle'])):
                raise ValueError('length mismatch')
            rec={k:a.example(v+g,target) for k,v in dict(ctx,real=z['context'],empty='').items()}
            if len({tuple(t for t in y if t!=-100) for x,y in rec.values()})!=1:
                raise ValueError('target changed')
            sets['local'].append(rec)
            counts[label+'_local']+=1
            if 'decoy' in ctx:
                sets['matched'].append(rec)
                counts[label+'_matched']+=1
            if not set(arguments(target)).intersection(z['context'].strip('[]\n').split()):
                sets['missed'].append(rec)
    return sets,dict(sites=FROZEN,counts=counts,n={k:len(v) for k,v in sets.items()},digest=digest(sets))


def run(mode):
    start()
    OUT.mkdir(exist_ok=True)
    data,meta=examples()
    if mode=='inventory':
        print(meta)
        if (OUT/'manifest.json').exists() and read(OUT/'manifest.json')!=meta:
            raise ValueError('diagnostic drift')
        atomic(OUT/'manifest.json',json.dumps(meta))
        return
    if mode!='score' or read(OUT/'manifest.json')!=meta:
        raise ValueError('preflight missing')
    result={}
    for seed in (29,41):
        for size in ('pilot','large'):
            trials(size,seed,0)
            name=key(size,seed,'L')
            model=load(name)
            groups=result[name]={}
            for k,examples_ in data.items():
                if not examples_:
                    continue
                arms=['oracle','real','empty']+(['decoy'] if k=='matched' else [])
                groups[k]={arm:score(model,[x[arm] for x in examples_]) for arm in arms}
            print(name,groups,flush=True)
            del model
    atomic(OUT/'report.json',json.dumps(dict(manifest=meta,groups=result),indent=2))


if __name__=='__main__':
    run(sys.argv[1])
