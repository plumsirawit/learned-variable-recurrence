"""E24 paired development sites and strict two-pass replay of candidate slates."""
from .lean_workers import LeanPool
from collections import Counter
import json
import sys
import time

from .capacity_panel import PANEL, FIXED, roots, unbalanced
from .capacity_report import phase, read, extract, summarize
from .cleanup import allowed, POST
from .control import ROOT, start, blocked, atomic
from .data import sha
from .dev import _compile
from .names import simp
from .second_step import digest
from .transition import mentions

OUT=ROOT/'restarts'
FIRST='be504862ba2decc095ed7a826b6c6ee698de619184e3e177b471c365a84c8a51'
SECOND='6c52b0f50a25b05139da5c3dd7fb868ab4a39a483b4fac0227ca3d95dbc9b09c'


def support():
    if sha((PANEL/'sites.json').read_bytes())!=FIRST or sha((PANEL/'second/sites.json').read_bytes())!=SECOND:
        raise ValueError('panel digest')
    rows=roots()
    if read(PANEL/'sites.json')!=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()))
                                 for r,p in rows]:
        raise ValueError('panel contents')
    _,records=phase('controls')
    base=set(read(PANEL/'finisher/summary.json')['solved'])
    for k in FIXED:
        base.update(summarize(extract(records,k))[1]['combined'])
    tasks={f'r{i}':(i,r,p,'') for i,(r,p) in enumerate(rows)}
    for site in read(PANEL/'second/sites.json'):
        i=site['i']
        row,p=rows[i]
        opener=simp(row,i)[0][0]
        rec=read(PANEL/f'second/goal-{i}.json')
        if (rec['key']!=digest(row,p,opener) or not allowed(opener,row['decl']) or
                mentions(row['decl'],opener)):
            raise ValueError('invalid opener')
        goal,=rec['result']
        if digest(dict(goal=goal,opener=opener,covered=i in base))!=site['digest']:
            raise ValueError('goal drift')
        tasks[f's{i}']=(i,dict(row,goal=goal),p,opener)
    if len(tasks)!=700 or len(base)!=74:
        raise ValueError('wrong sample')
    return tasks,base


def candidate(task,text):
    i,r,p,opener=task
    if not allowed(text,r['decl']) or mentions(r['decl'],text) or unbalanced(r):
        return None
    script=(opener+'\n  ' if opener else '')+text+POST
    return digest(p,r['decl'],script,32),p,r['decl'],script


def verify(data,folder=OUT):
    if blocked():
        raise SystemExit('stopped')
    key,p,name,script=data
    dest=folder/'checks'/(key+'.json')
    if not dest.exists():
        first=_compile(p,name,script,address_gib=32)
        again=None
        if first['why']=='verified':
            if blocked():
                raise SystemExit('stopped')
            again=_compile(p,name,script,address_gib=32)
        atomic(dest,json.dumps(dict(key=key,first=first,again=again)))
    rec=read(dest)
    if key!=rec['key']:
        raise ValueError('replay drift')
    first,again=rec['first'],rec['again']
    why=first['why']
    if why=='verified' and (again or {}).get('why')!='verified':
        why='failed_replay'
    return dict(why=why,check_s=first['seconds'],repeat_s=(again or {}).get('seconds',0.))


def study(tag,tasks,actions,folder=OUT,panels=None):
    dest=folder/(tag+'.json')
    if dest.exists():
        raise ValueError('already completed')
    (folder/'checks').mkdir(exist_ok=True,parents=True)
    jobs={}
    slots={}
    begin=time.monotonic()
    def flush(pool):
        if not jobs:
            return
        for _ in pool.map(lambda data: verify(data,folder),jobs.values()):
            pass
        jobs.clear()
    # Limit live prefix copies. Submit each script once, even across sites.
    seen=set()
    with LeanPool(max_workers=5) as pool:
        for k,task in tasks.items():
            if blocked():
                raise SystemExit('paused')
            if len(actions[k])!=8:
                raise ValueError('changed slot count')
            slots[k]=[]
            for t in actions[k]:
                v=candidate(task,t)
                slots[k].append(None if v is None else v[0])
                if v and v[0] not in seen:
                    jobs[v[0]]=v
                    seen.add(v[0])
            if len(jobs)>=(1024 if pool.limits else 200):
                flush(pool)
                print(tag,len(slots),len(seen),round(time.monotonic()-begin),flush=True)
        flush(pool)
    counts=Counter()
    for key in seen:
        r=read(folder/'checks'/(key+'.json'))
        counts[r['first']['why']]+=1
    atomic(dest,json.dumps(dict(tag=tag,panels=panels or [FIRST,SECOND],actions=digest(actions),slots=slots,
                               counts=counts,wall_s=time.monotonic()-begin)))
    print(tag,len(slots),counts,flush=True)


if __name__=='__main__':
    start()
    tasks,base=support()
    for tag in sys.argv[1:]:
        if tag=='names':
            actions={k:[a for a,n in simp(r,i)] for k,(i,r,p,o) in tasks.items()}
        else:
            from .restart_decode import generated
            actions,_=generated(tag,tasks)
        study(tag,tasks,actions)
