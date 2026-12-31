"""CPU E14c. Hold the first action and resulting Lean state fixed across checkpoints."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import time
import torch

from .capacity import name
from .capacity_metrics import names
from .capacity_panel import PANEL,cold,roots
from .capacity_report import extract,phase,read,summarize,FIXED
from .cleanup import POST,allowed
from .control import atomic,blocked,start
from .data import sha
from .names import simp
from .replicate import generate
from .replication_report import interval
from .transition import CACHE,check,mentions

OUT=PANEL/'second'
RUNS=('primary','paired','more')


def ensure():
    if blocked():
        raise SystemExit('stopped')


def cached(path,key,fn):
    ensure()
    if not path.exists():
        t=time.monotonic()
        result=fn()
        atomic(path,json.dumps(dict(key=key,result=result,seconds=time.monotonic()-t)))
    data=read(path)
    if data['key']!=key:
        raise ValueError('stale cache')
    return data


def digest(*values):
    return sha(json.dumps(values).encode())


def sites(rows):
    _,records=phase('controls')
    actions=extract(records,'name1')
    audited=read(CACHE/'controls.json')['name1']
    base=set(read(PANEL/'finisher/summary.json')['solved'])
    for k in FIXED:
        base.update(summarize(extract(records,k))[1]['combined'])
    def work(i):
        ensure()
        row,prefix=rows[i]
        a=actions[i]
        d=a['diagnostic']
        if (d['status']!='changed' or d['goals']!=1 or audited[str(i)]['audit']!='open' or
            any(a.get(k,{}).get('verified') for k in ('post','direct'))):
            return
        opener=a['tac']
        if opener!=simp(row,i)[0][0]:
            raise ValueError('wrong shared opener')
        key=digest(row,prefix,opener)
        data=cached(OUT/f'goal-{i}.json',key,lambda: check(prefix,row['decl'],opener,with_goals=True))
        goals=data['result']
        if isinstance(goals,list) and len(goals)==1 and goals[0].count('⊢')==1:
            return dict(goal=goals[0],opener=opener,covered=i in base)
    with ThreadPoolExecutor(max_workers=4) as pool:
        selected={i:r for i,r in enumerate(pool.map(work,range(len(rows)))) if r}
    print('selected',len(selected),'audited candidates',len(list(OUT.glob('goal-*.json'))),
          'already covered',sum(r['covered'] for r in selected.values()),flush=True)
    if not selected:
        raise ValueError('no sites')
    dest=OUT/'sites.json'
    info=[dict(i=i,digest=digest(r)) for i,r in selected.items()]
    if dest.exists() and read(dest)!=info:
        raise ValueError('sites changed')
    atomic(dest,json.dumps(info))
    return selected


def attempt(row,prefix,site,tac):
    decl=row['decl']
    if not allowed(tac,decl) or mentions(decl,tac):
        return 'unsupported'
    opener=site['opener']
    goals=check(prefix,decl,tac,opener=opener,with_goals=True)
    augmented=prefix+opener+'\n  '
    if not isinstance(goals,list):
        if goals=='unexpected_exit':
            return 'direct' if cold(augmented,decl,tac,False)['verified'] else 'uncertified'
        return goals
    if goals==[site['goal']]:
        return 'unchanged'
    return 'post' if cold(augmented,decl,tac,True)['verified'] else 'changed'


@torch.inference_mode()
def score(rows,selected,arm):
    folder=OUT/arm
    folder.mkdir(exist_ok=True)
    if arm in ('name','simp'):
        proposals={i:simp(r,i)[0][0] if arm=='name' else 'simp' for i,r in selected.items()}
        decode_s=0.
    else:
        inputs={i:(r,'') for i,r in selected.items()}
        pred=generate(arm,inputs,list(inputs),output=OUT)
        proposals={i:p[0][0] for i,p in pred.items()}
        decode_s=sum(read(p)['wall_s'] for p in (OUT/f'decode-{arm}').glob('*.json'))
    def work(i):
        key=digest(rows[i],selected[i],proposals[i],POST)
        return cached(OUT/(key+'.json'),key,lambda:attempt(*rows[i],selected[i],proposals[i]))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=dict(zip(selected,pool.map(work,selected),strict=True))
    status={i:r['result'] for i,r in results.items()}
    print(arm,Counter(status.values()),flush=True)
    atomic(folder/'summary.json',json.dumps(dict(status=status,decode_s=decode_s,
        checking_s=sum(r['seconds'] for r in results.values()))))


def runs(tag):
    return [name(*t) for t in names(tag)]


def report(tags):
    index=read(OUT/'sites.json')
    sites=read(PANEL/'sites.json')
    group={r['i']:sites[r['i']] for r in index}
    _,rec=phase('controls')
    base=set(read(PANEL/'finisher/summary.json')['solved'])
    for k in FIXED:
        base.update(summarize(extract(rec,k))[1]['combined'])
    summary=dict(n=len(group),files=len({r['file'] for r in group.values()}),arms={},pairs={})
    original={}
    for tag in tags:
        _,records=phase(tag)
        for arm in runs(tag):
            original[arm]=summarize(extract(records,arm))[1]['combined']
    events={}
    for arm in ['name','simp']+[r for tag in tags for r in runs(tag)]:
        data=read(OUT/arm/'summary.json')
        statuses={int(k):v for k,v in data['status'].items()}
        if statuses.keys()!=group.keys():
            raise ValueError('unmatched support')
        ok={i for i,s in statuses.items() if s in ('direct','post')}
        changed={i for i,s in statuses.items() if s in ('changed','post')}
        events[arm]=dict(proof=ok,progress=changed|ok)
        if arm=='simp':
            base.update(events['name']['proof']|ok)
        summary['arms'][arm]=dict(status=Counter(statuses.values()),proofs=len(ok),
            progress=len(changed|ok),added=len(ok-base) if arm not in ('name','simp') else None,
            decode_s=data['decode_s'],check_s=data['checking_s'])
    union=set()
    for arm,solved in original.items():
        wins=events[arm]['proof']
        union.update(wins)
        summary['arms'][arm]['new_after_root']=len(wins-base-solved)
    summary['neural_union']=len(union)
    for tag in tags:
        ref,*others=runs(tag)
        for arm in others:
            for key in ('proof','progress'):
                a,b=events[arm][key],events[ref][key]
                summary['pairs'][f'{tag}-{arm}-{key}']=dict(delta=len(a)-len(b),
                                                              interval_pp=interval(group,a,b))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    start()
    if sys.argv[1]=='report':
        report(sys.argv[2:])
    else:
        OUT.mkdir(exist_ok=True)
        rows=roots()
        if read(PANEL/'sites.json')!=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()))
                                     for r,p in rows]:
            raise ValueError('root panel drift')
        selected=sites(rows)
        for tag in sys.argv[1:]:
            for arm in (['name','simp'] if tag=='controls' else runs(tag)):
                if not (OUT/arm/'summary.json').exists():
                    score(rows,selected,arm)
