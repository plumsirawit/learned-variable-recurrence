"""E61. Recover hard training prompts, excluding E54, without using neural outcomes."""
from collections import Counter
import json
from .chars import read as alphabet
from .cleanup import POST,allowed
from .context_supply import VISIBLE,INPUTS
from .control import ROOT,start,atomic,blocked
from .group_supply import OUT as WIDE,SOURCE
from .lean_workers import LeanPool
from .local_audit import check
from .local_supply import OUT as OLD,eligible
from .novel import HUMAN,INV,SITE_SHA,sources,prefix,load,proposals
from .postlude_supply import WIDE_HASH
from .restarts import digest,verify
from .supply_confirm import exclusions,prompt,MARKER
from .transition import mentions

OUT=ROOT/'fresh'
LIMIT=1024


def make_job(r,p,t):
    return (digest(p,r['decl'],t+POST,32),p,r['decl'],t+POST)


def admissible(r,a,t):
    return (not MARKER.search(t) and allowed(t,r['decl']) and not mentions(r['decl'],t)
            and a.example(r['goal'],t) is not None)


def pool_rows():
    rows=load(HUMAN/'sources.json',INV)
    eligible(rows)
    old=[load(OLD/f'{i}.json') for i in range(len(rows))]
    prior=load(WIDE/'summary-16384.json',WIDE_HASH)
    wide=[load(WIDE/f'{i}.json') for i in range(len(rows)) if (WIDE/f'{i}.json').is_file()]
    if digest(old)!=SOURCE or digest(wide)!=prior['records']:
        raise ValueError('training inventory')
    wide={r['i']:r for r in wide}
    exposed={r['i']:r['contexts']['mixed'] for r in load(VISIBLE/'inputs.json',INPUTS)}
    pool=sources()
    f=proposals('F',pool)
    a=alphabet()
    forbidden=exclusions(a)
    seen=set()
    for j,(i,r) in enumerate(pool):
        if blocked():
            raise SystemExit('stopped')
        if j<LIMIT or i not in wide or i not in exposed:
            continue
        o,w=old[i],wide[i]
        sig=prompt(a,r['goal'])
        if (sig in forbidden or sig in seen or o['source']!=digest(r) or w['source']!=digest(r)
            or o['verdicts'][:2]!=['lean_error','lean_error'] or r!=rows[i]):
            raise ValueError('invalid prompt')
        seen.add(sig)
        if 'verified' in o['verdicts'] or any(x['pos'] for x in w['labels'].values()):
            continue
        if not all(admissible(r,a,t) for t in (r['action'],f[j])):
            continue
        yield dict(i=i,j=j,source=digest(r),ctx=exposed[i],heuristic=f[j]),r


def check_jobs(jobs,records,pool):
    outcomes=dict(zip(jobs,pool.map(lambda v:verify(v,OUT),jobs.values()),strict=True))
    if any(v['why']=='failed_replay' for v in outcomes.values()):
        raise ValueError('failed replay')
    winners={k:(dict(records[k],decl_line=records[k]['line']),d[1],d[-1])
             for k,d in jobs.items() if outcomes[k]['why']=='verified'}
    ok=dict(pool.map(lambda v:check(OUT,v),winners.items()))
    if len(ok)!=len(winners) or set(ok.values())-{'verified'}:
        raise ValueError('bad confirmation')
    return outcomes


def build():
    start()
    for sub in ('checks','suffix'):
        (OUT/sub).mkdir(exist_ok=True,parents=True)
    ready=[]
    results=[]
    counts=Counter()
    controls=Counter()
    stream=iter(pool_rows())
    from itertools import islice
    with LeanPool(5) as pool:
        while len(ready)<LIMIT and (batch:=list(islice(stream,256))):
            jobs={}
            records={}
            for x,r in batch:
                p=prefix(r)
                x['keys']=[]
                for t in (r['action'],x['heuristic']):
                    d=make_job(r,p,t)
                    jobs[d[0]]=d
                    records[d[0]]=r
                    x['keys'].append(d[0])
            v=check_jobs(jobs,records,pool)
            counts.update(z['why'] for z in v.values())
            for x,r in batch:
                x['verdicts']=[v[k]['why'] for k in x['keys']]
                results.append(x)
                controls.update(x['verdicts'])
                if x['verdicts']==['lean_error','lean_error'] and len(ready)<LIMIT:
                    ready.append(x)
            print(len(results),len(ready),counts,flush=True)
    rec=dict(sites=SITE_SHA,wide=WIDE_HASH,inputs=INPUTS,counts=counts,controls=controls,ready=ready,
             results=digest(results))
    atomic(OUT/'controls.json',json.dumps(results))
    atomic(OUT/'panel.json',json.dumps(rec))
    print(digest(ready))


if __name__=='__main__':
    build()
