"""E61. Fresh eight-way on-policy draws on the frozen hard training roots."""
import json
import sys
import time
from .capacity import usage,remaining
from .context_draws import trials,tag
from .control import start,atomic,END
from .data import sha
from .decode import main as decode
from .fresh_panel import OUT,pool_rows,make_job,prefix,load,SITE_SHA,WIDE_HASH,INPUTS,digest,LIMIT
from .novel import sources
from .restart_decode import read_batches

PANEL='d5d921591543a6dda04d35a9eb78fe75448fbb3c42828f96d175e8fbcd27d557'
SIZES=('pilot','large')
SEEDS=(29,41)


def plan(size,seed):
    if size not in SIZES or seed not in SEEDS:
        raise ValueError('unknown policy')
    _,run,_=next(t for t in trials(size,seed,0) if t[0]==tag('main',size,seed,'L',0))
    return f'fresh-{size}-{seed}',run,6100000+10000*seed


def panel():
    data=load(OUT/'panel.json',PANEL)
    rows=load(OUT/'controls.json')
    subset=[x for x in rows if x['verdicts']==['lean_error','lean_error']][:LIMIT]
    if (data['ready']!=subset or len(subset)!=LIMIT or digest(rows)!=data['results']
        or [data[k] for k in ('sites','wide','inputs')]!=[SITE_SHA,WIDE_HASH,INPUTS]):
        raise ValueError('panel drift')
    pool=sources()
    lookup={}
    for x in subset:
        i,r=pool[x['j']]
        if i!=x['i'] or digest(r)!=x['source'] or x['j']<LIMIT or str(i) in lookup:
            raise ValueError('wrong source')
        lookup[str(i)]=(r,x['ctx'],x['heuristic'])
    return lookup


def preflight():
    from itertools import islice
    start()
    tasks=panel()
    controls=load(OUT/'controls.json')
    n=0
    for (x,r),z in zip(islice(pool_rows(),len(controls)),controls,strict=True):
        p=prefix(r)
        keys=[make_job(r,p,t)[0] for t in (r['action'],x['heuristic'])]
        if dict(x,keys=keys,verdicts=z['verdicts'])!=z:
            raise ValueError('control path drift')
        for k,w in zip(keys,z['verdicts'],strict=True):
            rec=load(OUT/'checks'/(k+'.json'))
            if rec['key']!=k or rec['first']['why']!=w:
                raise ValueError('changed control')
        if str(x['i']) in tasks:
            n+=1
    if n!=LIMIT:
        raise ValueError('unmatched tasks')
    for s in SIZES:
        for seed in SEEDS:
            print(plan(s,seed))
    print('files',len({r['file'] for r,c,f in tasks.values()}))
    atomic(OUT/'ready',PANEL)


def inputs(tasks):
    return {k:({'goal':c+r['goal']},'') for k,(r,c,_) in tasks.items()},list(tasks)


def generated(size,seed,tasks):
    spec=plan(size,seed)
    if load(OUT/(spec[0]+'.done'))!=list(spec):
        raise ValueError('missing samples')
    data={k:(int(k),r,p,'') for k,(r,p) in inputs(tasks)[0].items()}
    return read_batches(spec[0],data,spec[1],spec[2],OUT)


def draw(job):
    start()
    _,size,s=job.split('-')
    spec=plan(size,int(s))
    used=sum(3600*t['gpu_h']+2 for t in usage() if t['name'].startswith('d1-medium-fresh-'))
    if min(1800-used,remaining(),END-time.time()-300)<330:
        raise SystemExit('time limit')
    if job!=spec[0] or (OUT/'ready').read_text()!=PANEL:
        raise ValueError('unreviewed panel')
    decode([spec],budget=270,support_fn=lambda:inputs(panel()),output=OUT)
    atomic(OUT/(job+'.done'),json.dumps(spec))


if __name__=='__main__':
    if sys.argv[1]=='preflight':
        preflight()
    else:
        draw(sys.argv[1])
