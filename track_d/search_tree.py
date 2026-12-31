"""E47. Bounded best-first expansions with fresh Lean process feedback."""
from itertools import zip_longest
import json
import sys
import time

from .capacity_panel import unbalanced
from .chars import read as alphabet
from .cleanup import allowed
from .context_draws import PANELS,support,SELECTOR
from .control import blocked,start,atomic
from .kernel_actions import TRAINING,actions
from .lean_workers import LeanPool
from .local_retrieval import HEADER,panel
from .names import simp
from .novel import load
from .premise_groups import exact,groups
from .restarts import digest,read
from .search_lean import OUT,request,run
from .transition import mentions
from .visible_names import contexts

ARMS=('symbol','pilot','large')
SEEDS=(29,41)


def cohort():
    inputs,_=support()
    rows={}
    for label in PANELS:
        data=panel(label)
        if len(data)!=512 or [digest(r,p) for r,p in data]!=[v['site'] for v in inputs[label]]:
            raise ValueError('incorrect panel')
        for i,(r,p) in enumerate(data):
            if inputs[label][i]['goal']!=r['goal']:
                raise ValueError('wrong input')
            rows[f'{label}-{i}']=(r,p)
    return rows


def initial(goal):
    return dict(frontier=[[0,0,[],goal]],seen=[goal],history=[],won=False)


def propose(r,p,goal,models,seed):
    pos=r['decl_line']-1
    past=''.join(p.splitlines(keepends=True)[:pos])
    recent=list(dict.fromkeys(reversed([m[1] for m in HEADER.finditer(past)])))
    a=groups(exact(goal,recent),4)
    state=dict(r,goal=goal)
    b=actions(state,p,models)
    lex=[t for t,_ in simp(state,0)]
    if seed==29:
        top=['skip',a[0],b['apply-full'][0],lex[0],'ext','simp']
        rest=[a,b['apply-full'],lex,b['simp-full'],['constructor','intro','rfl','ring','omega','linarith']]
    else:
        top=[b['simp-full'][0],a[1],b['apply-full'][1],'constructor','ring','norm_num']
        rest=[b['simp-full'],lex,a,b['apply-full'],['ext','skip','simp','linarith','positivity','rfl']]
    return list(dict.fromkeys(top+[s for row in zip_longest(*rest,fillvalue='') for s in row if s]))


def slate(name,symbol,neural,n):
    order=[('s',t) for t in symbol[:2]]
    for a,b in zip_longest(neural,symbol[2:],fillvalue=''):
        order.extend([('n',a),('s',b)])
    seen=set()
    seq=[]
    for src,t in order:
        if t in seen or not allowed(t,name) or mentions(name,t):
            continue
        seq.append([src,t])
        seen.add(t)
        if len(seq)==n:
            break
    return seq


def advance(state,node,info,checks):
    if state['won'] or state['frontier'].pop(0)!=node:
        raise ValueError('stale node')
    _,_,path,goal=node
    if goal not in state['seen']:
        raise ValueError('unreachable node')
    info.update(path=path,goal=goal,calls=[])
    for j,(src,t,key,x) in enumerate(checks):
        why=x['why']
        if why=='open':
            g=x['goal']
            if g in state['seen']:
                why='duplicate'
            else:
                state['seen'].append(g)
                state['frontier'].append([j-len(path),len(state['seen']),path+[t],g])
        info['calls'].append(dict(src=src,tac=t,key=key,why=why,seconds=x['seconds'],
            audit_s=sum(y['seconds'] for y in x['audits']),audit_n=len(x['audits'])))
        if why=='verified':
            state['won']=True
            break
    state['history'].append(info)
    state['frontier'].sort()
    if state['won']:
        state['frontier'].clear()


def tag(arm,seed,wave):
    if arm not in ARMS or seed not in SEEDS or wave not in (0,1,2):
        raise ValueError('unknown search')
    return f'{arm}-{seed}-{wave}'


def prior(rows,arm,seed,wave):
    label=tag(arm,seed,wave)
    sig=digest([digest(k,r,p) for k,(r,p) in rows.items()])
    if wave==0:
        return sig,{k:initial(r['goal']) for k,(r,p) in rows.items()}
    prev=load(OUT/(tag(arm,seed,wave-1)+'.json'))
    if prev['sites']!=sig or list(prev['states'])!=list(rows) or prev['tag']!=tag(arm,seed,wave-1):
        raise ValueError('wrong cohort')
    return sig,prev['states']


def prompts(rows,states,models):
    a=alphabet()
    result={}
    for k,s in states.items():
        if blocked():
            raise SystemExit('paused')
        if not s['frontier']:
            continue
        r,p=rows[k]
        goal=s['frontier'][0][-1]
        t=time.monotonic()
        ctx=contexts(a,goal,r['decl'],r['decl_line'],p,models)['mixed'][0]
        result[k]=dict(goal=ctx+goal,context_s=time.monotonic()-t,node=digest(s['frontier'][0]))
    return result


def step(arm,seed,wave):
    start()
    label=tag(arm,seed,wave)
    (OUT/'checks').mkdir(exist_ok=True,parents=True)
    dest=OUT/(label+'.json')
    if dest.exists():
        raise ValueError('already complete')
    rows=cohort()
    sig,states=prior(rows,arm,seed,wave)
    models=load(SELECTOR/'training.json',TRAINING)['models']
    samples={}
    if arm!='symbol':
        from .search_draw import read_samples
        samples=read_samples(arm,seed,wave,states,rows,models)
    info={}
    jobs={}
    begin=time.monotonic()
    for k,state in states.items():
        if blocked():
            raise SystemExit('paused')
        if not state['frontier']:
            continue
        node=state['frontier'][0]
        _,_,path,goal=node
        r,p=rows[k]
        if unbalanced(r):
            state['frontier'].clear()
            continue
        t=time.monotonic()
        sym=propose(r,p,goal,models,seed)
        entry=samples[k] if arm!='symbol' else {}
        seq=slate(r['decl'],sym,entry.get('slate',[]),6 if wave==0 else 4)
        stats=dict(entry,retrieve_s=time.monotonic()-t)
        batch=[]
        for src,tac in seq:
            job=request(r,p,path+[tac])
            jobs[job[0]]=job
            batch.append((src,tac,job[0]))
        info[k]=(node,stats,batch)
    print(label,len(info),len(jobs),flush=True)
    with LeanPool(5) as pool:
        checked=dict(zip(jobs,pool.map(run,jobs.values()),strict=True))
    for k,(node,stats,batch) in info.items():
        advance(states[k],node,stats,[(src,tac,key,checked[key]) for src,tac,key in batch])
    data=dict(tag=label,sites=sig,states=states,seconds=time.monotonic()-begin,jobs=len(jobs),
              active=sum(bool(x['frontier']) for x in states.values()),solved=sum(x['won'] for x in states.values()))
    print(label,data['active'],data['solved'],round(data['seconds'],2),flush=True)
    if arm!='symbol' and wave<2:
        y=prompts(rows,states,models)
        atomic(OUT/(tag(arm,seed,wave+1)+'-inputs.json'),json.dumps(y))
    atomic(dest,json.dumps(data))


if __name__=='__main__':
    step(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
