"""E46. First-stream human-action likelihood, copy diagnostics and Lean state transitions."""
from collections import Counter
import json
import sys
from .capacity_metrics import reference,score,arguments,identifiers
from .capacity_panel import unbalanced
from .chars import read as alphabet
from .context_adapt import key,ARMS
from .context_check import generated,SIZES
from .context_draws import OUT,tag,support,FROZEN,trials
from .control import start,blocked,atomic
from .lean_workers import LeanPool
from .local_retrieval import panel
from .progress import run as probe
from .restarts import candidate,read,digest
from .scale_eval import load
from .transition import check,mentions
from .visible_names import visible

SEEDS=(29,41)


def inventory(label):
    rows=panel(label)
    prompts,_=support()
    for (r,p),info in zip(rows,prompts[label],strict=True):
        if digest(r,p)!=info['site'] or r['goal']!=info['goal']:
            raise ValueError('site drift')
    return rows,prompts


def likelihood(label):
    start()
    rows,prompts=inventory(label)
    refs=reference(rows)
    a=alphabet()
    full={arm:[] for arm in ARMS}
    for item,t in zip(prompts[label],refs,strict=True):
        if blocked():
            raise SystemExit('paused')
        for arm in ARMS:
            ex=a.example((item['context'] if arm=='L' else '')+item['goal'],t)
            if ex:
                full[arm].append(ex)
    if [list(filter(lambda v:v!=-100,y)) for _,y in full['G']]!=[list(filter(lambda v:v!=-100,y)) for _,y in full['L']]:
        raise ValueError('target mismatch')
    report=dict(inputs=FROZEN,targets=digest(refs),models={})
    for seed in SEEDS:
        for size in SIZES:
            trials(size,seed,0)
            for arm in ARMS:
                run=key(size,seed,arm)
                model=load(run)
                m=report['models'][run]=dict(actual=score(model,full[arm]))
                if arm=='L':
                    m['without']=score(model,full['G'])
                print(run,m,flush=True)
                del model
    atomic(OUT/label/'likelihood.json',json.dumps(report))


def copies(gold,text,shown,names):
    want=arguments(gold)
    pred=arguments(text)
    hit=pred&want
    z=Counter(exact=int(gold==text),nonempty=int(bool(text)),any=int(bool(hit)))
    for tag,c in [('pred',pred),('want',want),('hit',hit)]:
        z[tag]=sum(c.values())
        z[tag+'_absent']=sum(n for w,n in c.items() if w not in shown)
        z[tag+'_supplied']=sum(n for w,n in c.items() if w in names)
        z[tag+'_new']=sum(n for w,n in c.items() if w in names and w not in shown)
    return z


def transition(folder,i,r,p,actions):
    if blocked():
        raise SystemExit('stopped')
    signature=digest(FROZEN,r,p,actions)
    path=folder/f'{i}.json'
    if not path.exists():
        unique=list(dict.fromkeys(t for t in actions.values() if t and not mentions(r['decl'],t)))
        if not unique or unbalanced(r):
            detail={}
        else:
            rec=probe(p,r['decl'],unique)
            statuses=[x['status'] for x in rec['rows']] if rec['status']=='ok' else [rec['status']]*len(unique)
            detail={t:dict(status=q,audit=check(p,r['decl'],t) if q=='changed' else None)
                    for t,q in zip(unique,statuses,strict=True)}
        atomic(path,json.dumps(dict(signature=signature,detail=detail)))
    saved=read(path)
    if saved['signature']!=signature:
        raise ValueError('transition mismatch')
    return saved['detail']


def states(label):
    start()
    rows,prompts=inventory(label)
    refs=reference(rows)
    a=alphabet()
    source=OUT/label
    folder=source/'states'
    folder.mkdir(exist_ok=True)
    totals={}
    predictions={}
    wins={}
    for seed in SEEDS:
        summary=read(source/f'report-{seed}-0.json')
        for size in SIZES:
            for arm in ARMS:
                actions,_=generated(label,size,seed,arm,0,prompts)
                name=tag(label,size,seed,arm,0)
                slots=read(source/(name+'.json'))
                if slots['actions']!=digest(actions):
                    raise ValueError('slate drift')
                predictions[name]=[actions[str(i)][0] for i in range(len(rows))]
                wins[name]=set()
                totals[name]=dict(status=Counter(),audit=Counter(),counts=Counter(),copy=Counter())
                for i,(r,p) in enumerate(rows):
                    if blocked():
                        raise SystemExit('paused')
                    t=predictions[name][i]
                    v=candidate((i,r,p,''),t)
                    if (v and v[0])!=slots['slots'][str(i)][0]:
                        raise ValueError('script drift')
                    if v:
                        receipt=read(source/'checks'/(v[0]+'.json'))
                        if receipt['key']!=v[0]:
                            raise ValueError('key mismatch')
                        if (receipt['first']['why']=='verified' and receipt['again']['why']=='verified'
                            and read(source/'suffix'/(v[0]+'.json'))['result']['why']=='verified'):
                            wins[name].add(i)
                    shown=set(identifiers(visible(a,r['goal'])))
                    terms=set(prompts[label][i]['context'].strip().strip('[]').split())
                    totals[name]['copy'].update(copies(refs[i],t,shown,terms))
                if len(wins[name])!=summary['arms'][size+'-'+arm]['prefix'][0]:
                    raise ValueError('coverage drift')
    def work(i):
        return transition(folder,i,*rows[i],{name:v[i] for name,v in predictions.items()})
    with LeanPool(max_workers=5) as pool:
        for i,record in enumerate(pool.map(work,range(len(rows)))):
            for name,seq in predictions.items():
                rec=record.get(seq[i],dict(status='excluded',audit=None))
                status=rec['status']
                d=totals[name]
                d['status'][status]+=1
                if rec['audit']:
                    d['audit'][rec['audit']]+=1
                d['counts'].update(parsed=status in ('closed','changed','unchanged','error','admission','parsed_only'),
                    applied=status in ('closed','changed','unchanged'),opened=rec['audit']=='open',
                    continued=rec['audit']=='open' and i in wins[name],verified=i in wins[name])
            if i%64==63:
                print(i+1,flush=True)
    atomic(source/'transitions.json',json.dumps(dict(inputs=FROZEN,targets=digest(refs),arms=totals),indent=2))


if __name__=='__main__':
    {'states':states,'nll':likelihood}[sys.argv[1]](sys.argv[2])
