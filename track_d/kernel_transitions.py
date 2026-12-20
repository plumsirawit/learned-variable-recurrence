"""E43b. Probe application and independently establish open states without awarding proofs."""
from collections import Counter
import json
import sys

from .control import atomic,blocked,start
from .kernel_actions import OUT,TRAINING,prepared
from .lean_workers import LeanPool
from .progress import run as probe
from .restarts import candidate,digest,read
from .transition import check

CUTS=(1,2,4,8)


def diagnose(folder,i,r,p,slates):
    if blocked():
        raise SystemExit('paused')
    ids={}
    scripts={}
    for tag,acts in slates.items():
        keys=ids[tag]=[]
        for text in acts:
            v=candidate((i,r,p,''),text)
            if v:
                scripts[v[0]]=text
            keys.append(v and v[0])
    path=folder/f'{i}.json'
    signature=digest(r,p,ids,TRAINING)
    if not path.exists():
        record=probe(p,r['decl'],list(scripts.values())) if scripts else dict(status='empty')
        detail=[v['status'] for v in record['rows']] if record['status']=='ok' else [record['status']]*len(scripts)
        status=dict(zip(scripts,detail,strict=True))
        goals={}
        for k,s in status.items():
            if s=='changed':
                goals[k]=check(p,r['decl'],scripts[k],with_goals=True)
        atomic(path,json.dumps(dict(signature=signature,status=status,goals=goals,
                                    seconds=record.get('seconds',0.),probe=record['status'])))
    data=read(path)
    if (data['signature']!=signature or set(data['status'])!=set(scripts) or
        set(data['goals'])!={k for k,v in data['status'].items() if v=='changed'}):
        raise ValueError('stale probe')
    return ids,data


def screen(key):
    start()
    rows,identity,_,_,props=prepared(key)
    folder=OUT/(key+'-states')
    folder.mkdir(exist_ok=True)
    def work(i):
        return diagnose(folder,i,*rows[i],{tag:d[str(i)] for tag,d in props.items()})
    result=[]
    with LeanPool(max_workers=5) as pool:
        for ids,data in pool.map(work,range(len(rows))):
            result.append(data['signature'])
            if len(result)%64==0:
                print(len(result),flush=True)
    atomic(folder/'complete.json',json.dumps(dict(sites=identity,actions=digest(props),signatures=result)))


def events(items):
    verified={i for i,(s,v,ok) in enumerate(items) if ok}
    opened={i for i,(s,v,ok) in enumerate(items) if s=='changed' and isinstance(v,list) and v}
    applicable=any(s in ('changed','closed','unchanged') for s,_,_ in items)
    return dict(applicable=applicable,opened=bool(opened),continued=bool(verified&opened),
                unsolved_open=bool(opened and not verified),verified=bool(verified))


def report(key):
    start()
    rows,identity,_,_,props=prepared(key)
    source=OUT/key
    folder=OUT/(key+'-states')
    proofs=read(source/'report.json')
    gate=read(folder/'complete.json')
    if any(d['sites']!=identity or d['actions']!=digest(props) for d in (proofs,gate)):
        raise ValueError('site or proposal drift')
    slates={tag:read(source/(tag+'.json')) for tag in props}
    summary={tag:[Counter() for k in CUTS] for tag in props}
    counts=Counter()
    cold=Counter()
    probes=Counter()
    for i,(r,p) in enumerate(rows):
        if not (folder/f'{i}.json').exists():
            raise ValueError('missing diagnostics')
        ids,data=diagnose(folder,i,r,p,{tag:d[str(i)] for tag,d in props.items()})
        if data['signature']!=gate['signatures'][i]:
            raise ValueError('signature drift')
        probes[data['probe']]+=1
        counts.update(data['status'].values())
        cold.update('open' if isinstance(g,list) and g else str(g) for g in data['goals'].values())
        detail={}
        for k,status in data['status'].items():
            rec=read(source/'checks'/(k+'.json'))
            if rec['key']!=k:
                raise ValueError('wrong check')
            ok=(rec['first']['why']=='verified' and rec['again']['why']=='verified' and
                read(source/'suffix'/(k+'.json'))['result']['why']=='verified')
            detail[k]=(status,data['goals'].get(k),ok)
        for tag,keys in ids.items():
            if keys!=slates[tag]['slots'][str(i)]:
                raise ValueError('order drift')
            for k,out in zip(CUTS,summary[tag],strict=True):
                out.update(events([detail[x] for x in keys[:k] if x]))
    for tag,curve in summary.items():
        if [u['verified'] for u in curve]!=proofs['arms'][tag]['prefix']:
            raise ValueError('verification drift')
    output=dict(sites=identity,counts=counts,cold=cold,probes=probes,summary=summary)
    atomic(folder/'report.json',json.dumps(output,indent=2))
    print(counts,cold,probes)


if __name__=='__main__':
    {'screen':screen,'report':report}[sys.argv[1]](sys.argv[2])
