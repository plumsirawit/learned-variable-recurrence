"""E55. Compare rollback slates with individually executed E47 scripts."""
from collections import Counter
from functools import partial
import json
import sys
import time
from .branch_probe import OUT,run
from .control import start,atomic,blocked
from .lean_workers import LeanPool
from .search_report import cohort,validate,read,digest,OUT as SOURCE
from .search_lean import probe,request


def plans():
    x=read(SOURCE/'pilot-29-2.json')
    rows=cohort()
    if x['sites']!=digest([digest(k,r,p) for k,(r,p) in rows.items()]) or x['tag']!='pilot-29-2':
        raise ValueError('wrong sites')
    items=[]
    for k,(r,p) in rows.items():
        s=x['states'][k]
        validate(s,r,p)
        for j,node in enumerate(s['history']):
            if node['calls']:
                items.append((digest('E55',k,j),r,p,node))
    return sorted(items,key=lambda z:z[0])


def evaluate(item,*,reverse=False):
    key,r,p,node=item
    ts=[c['tac'] for c in node['calls']]
    order=ts[::-1] if reverse else ts
    tag=digest(key,p,r['decl'],node['path'],order,reverse)
    dest=OUT/'audit'/(tag+'.json')
    if not dest.exists():
        res=run(p,r['decl'],node['path'],order)
        atomic(dest,json.dumps(dict(key=tag,result=res)))
    x=read(dest)
    if x['key']!=tag:
        raise ValueError('stale probe')
    status=x['result']['status']
    vals=x['result'].get('rows',[dict(status=status,goal='') for t in order])
    if reverse:
        vals=vals[::-1]
    return x['result']['seconds'],[(v['status'],v['goal'].strip()) for v in vals]


def single(job):
    key,r,p,body=job
    begin=time.monotonic()
    status,goal=probe(p,body)
    return status,goal,time.monotonic()-begin


def main(mode):
    start()
    all_nodes=plans()
    items=all_nodes if mode=='full' else all_nodes[:256]
    (OUT/'audit').mkdir(exist_ok=True)
    timed={}
    jobs=[request(r,p,node['path']+[c['tac']]) for _,r,p,node in items for c in node['calls']]
    references=[read(SOURCE/'checks'/(j[0]+'.json')) for j in jobs]
    if mode=='single':
        with LeanPool(5) as pool:
            begin=time.monotonic()
            raw=list(pool.map(single,jobs))
        totals=dict(wall=time.monotonic()-begin,seconds=sum(r[2] for r in raw),n=len(jobs),
            mismatch=sum((s if s!='closed' else 'verified',g)!=(v['why'],v['goal'])
                         for (s,g,_),v in zip(raw,references,strict=True)))
    elif mode in ('slice','full'):
        results=[]
        with LeanPool(5) as pool:
            for rev in ([False,True] if mode=='slice' else [False]):
                begin=time.monotonic()
                data=list(pool.map(partial(evaluate,reverse=rev),items))
                timed[str(rev)]=dict(wall=time.monotonic()-begin,seconds=sum(a for a,_ in data))
                results.append([v for _,rows in data for v in rows])
                print(rev,timed[str(rev)],flush=True)
        differences=sum(a!=b for a,b in zip(results[0],results[-1],strict=True))
        matrix=Counter()
        for (s,g),v in zip(results[0],references,strict=True):
            if blocked():
                raise SystemExit('paused')
            if s==v['why']=='open' and g!=v['goal']:
                s='different'
            matrix[v['why']+'-'+s]+=1
        totals=dict(timed=timed,original_seconds=sum(v['seconds'] for v in references),
                    nodes=len(items),n=len(jobs),order_diff=differences if mode=='slice' else None,matrix=matrix)
    else:
        raise ValueError('unknown test')
    print(totals,flush=True)
    atomic(OUT/(mode+'.json'),json.dumps(totals,indent=2))


if __name__=='__main__':
    main(sys.argv[1])
