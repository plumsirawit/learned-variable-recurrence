"""E57. Replay four shared symbolic calls before invoking a policy."""
from itertools import zip_longest
import json
import sys
import time

from .cleanup import allowed
from .control import atomic,blocked,start
from .deferred_draw import spec,OUT,prompts,samples
from .lean_workers import LeanPool
from .search_report import validate
from .search_tree import initial,advance,cohort,propose,tag,unbalanced,mentions,request,run
from .search_tree import OUT as OLD,digest,read,SELECTOR,load,TRAINING


def action_order(decl,symbol,neural,wave):
    pairs=[('s',t) for t in symbol]
    def ready(seq):
        result=[]
        seen=set()
        for src,t in seq:
            if t not in seen and allowed(t,decl) and not mentions(decl,t):
                seen.add(t)
                result.append([src,t])
        return result
    clean=ready(pairs)
    if wave==0:
        return ready(clean[:4]+[('n',t) for t in neural]+clean[4:])[:6]
    seq=clean[:1]
    for n,s in zip_longest(neural,clean[1:]):
        if n:
            seq.append(('n',n))
        if s:
            seq.append(s)
    return ready(seq)[:4]


def initial_states(rows,seed,sig):
    plan=tag('symbol',seed,0)
    old=read(OLD/(plan+'.json'))
    if old['sites']!=sig or old['tag']!=plan or list(old['states'])!=list(rows):
        raise ValueError('symbolic receipt')
    states={}
    for k,(r,p) in rows.items():
        x=old['states'][k]
        validate(x,r,p)
        if unbalanced(r):
            if x['history'] or x['frontier']:
                raise ValueError('invalid header')
            states[k]=x
        elif x['won'] and len(x['history'][0]['calls'])<=4:
            states[k]=x
        else:
            if len(x['history'][0]['calls'])<4:
                raise ValueError('incomplete opening')
            states[k]=initial(r['goal'])
    return states,old['states']


def common(rows):
    return digest([digest(k,r,p) for k,(r,p) in rows.items()])


def prepare():
    start()
    (OUT/'checks').mkdir(exist_ok=True,parents=True)
    rows=cohort()
    sig=common(rows)
    for seed in (29,41):
        states,_=initial_states(rows,seed,sig)
        opening=prompts(states)
        print(seed,len(opening),sum(v['won'] for v in states.values()))
        for size in ('pilot','large'):
            for mode in ('compact','broad'):
                label=spec(size,seed,mode,0)[0]
                path=OUT/(label+'-inputs.json')
                if path.exists() and list(read(path).items())!=list(opening.items()):
                    raise ValueError('initial inputs changed')
                atomic(path,json.dumps(opening))


def folder(key):
    return OLD if (OLD/'checks'/(key+'.json')).is_file() else OUT


def evaluate(job):
    return run(job,folder(job[0]))


def step(size,seed,mode,wave):
    start()
    label=spec(size,seed,mode,wave)[0]
    dest=OUT/(label+'.json')
    if dest.exists():
        raise ValueError('already complete')
    rows=cohort()
    sig=common(rows)
    if wave==0:
        states,control=initial_states(rows,seed,sig)
    else:
        prev=spec(size,seed,mode,wave-1)[0]
        result=read(OUT/(prev+'.json'))
        if result['tag']!=prev or result['sites']!=sig or list(result['states'])!=list(rows):
            raise ValueError('wrong previous wave')
        states=result['states']
    models=load(SELECTOR/'training.json',TRAINING)['models']
    slates=samples(size,seed,mode,wave,states)
    info={}
    jobs={}
    for k,z in slates.items():
        if blocked():
            raise SystemExit('paused')
        r,p=rows[k]
        node=states[k]['frontier'][0]
        _,_,path,goal=node
        begin=time.monotonic()
        sym=propose(r,p,goal,models,seed)
        seq=action_order(r['decl'],sym,z['slate'],wave)
        stats=dict(z,retrieve_s=time.monotonic()-begin)
        batch=[]
        for src,tac in seq:
            job=request(r,p,path+[tac])
            jobs[job[0]]=job
            batch.append((src,tac,job[0]))
        if not wave and [v[2] for v in batch[:4]]!=[v['key'] for v in control[k]['history'][0]['calls'][:4]]:
            raise ValueError('changed early search')
        info[k]=(node,stats,batch)
    print(label,len(slates),len(jobs),flush=True)
    with LeanPool(5) as pool:
        checked=dict(zip(jobs,pool.map(evaluate,jobs.values()),strict=True))
    for k,(node,stats,batch) in info.items():
        advance(states[k],node,stats,[(src,tac,key,checked[key]) for src,tac,key in batch])
    data=dict(tag=label,sites=sig,states=states,jobs=len(jobs),
              active=sum(bool(x['frontier']) for x in states.values()),solved=sum(x['won'] for x in states.values()))
    print(label,data['active'],data['solved'],flush=True)
    if wave<2:
        atomic(OUT/(spec(size,seed,mode,wave+1)[0]+'-inputs.json'),json.dumps(prompts(states)))
    atomic(dest,json.dumps(data))


if __name__=='__main__':
    if sys.argv[1]=='prepare':
        prepare()
    else:
        _,size,s,mode,w=sys.argv[1].split('-')
        step(size,int(s),mode,int(w))
