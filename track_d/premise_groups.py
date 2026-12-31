"""E39. Fixed premise and fixed Lean-call budgets with exact goal-name ordering."""
from collections import Counter
import json
import sys
from lvr.leanlex import lex
from .control import ROOT,atomic,blocked,start
from .lean_workers import LeanPool
from .local_audit import check
from .local_retrieval import OUT as EARLIER,panel,propose
from .paired_reports import compare
from .restart_report import matched,score,winners
from .restarts import candidate,digest,read,study,verify

OUT=ROOT/'premise-groups'
WIDTHS=(1,2,4)


def exact(goal,names):
    words={s for k,s in lex(goal.rsplit('⊢',1)[-1]) if k=='ID'}
    leaves={s.split('.')[-1] for s in words}
    return sorted(names,key=lambda n:n in words or n.split('.')[-1] in leaves,reverse=True)


def groups(names,width):
    if width not in WIDTHS or len(set(names))!=len(names):
        raise ValueError('invalid group')
    ts=['simp ['+', '.join(names[j:j+width])+']' for j in range(0,min(len(names),width*8),width)]
    return ts+['']*(8-len(ts))


def proposals(rows):
    actions={}
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('paused')
        _,names=propose(r,p,i)
        for tag,ns in [('near',names[:8]),('all',names)]:
            ordered=exact(r['goal'],ns)
            for w in WIDTHS:
                actions.setdefault(tag+str(w),{})[str(i)]=groups(ordered,w)
    return actions


def reconstruct(folder,tag,acts,tasks,identity,jobs):
    rec=read(folder/(tag+'.json'))
    if rec['tag']!=tag or rec['panels']!=[identity] or rec['actions']!=digest(acts) or set(rec['slots'])!=set(tasks):
        raise ValueError('changed group')
    policy={}
    for k,task in tasks.items():
        i,r,p,_=task
        batch=policy[i]=[]
        for text,saved in zip(acts[k],rec['slots'][k],strict=True):
            data=candidate(task,text)
            if (data and data[0])!=saved:
                raise ValueError('changed script')
            if not data:
                batch.append(None)
                continue
            if not (folder/'checks'/(saved+'.json')).exists():
                raise ValueError('missing check')
            status=verify(data,folder)
            if status['why']=='verified':
                jobs[saved]=(r,p,data[-1])
            batch.append((saved,status))
    return policy


def run(key):
    start()
    rows=panel(key)
    folder=OUT/key
    ident=digest([digest(r,p) for r,p in rows])
    tasks={str(i):(i,r,p,'') for i,(r,p) in enumerate(rows)}
    sites={i:r for i,(r,p) in enumerate(rows)}
    actions=proposals(rows)
    jobs={}
    policies={}
    for tag,acts in actions.items():
        if not (folder/(tag+'.json')).exists():
            study(tag,tasks,acts,folder,panels=[ident])
        policies[tag]=reconstruct(folder,tag,acts,tasks,ident,jobs)
    (folder/'suffix').mkdir(exist_ok=True)
    with LeanPool(max_workers=5) as pool:
        checks=dict(pool.map(lambda v:check(folder,v),jobs.items()))
    if set(checks.values())!={'verified'}:
        raise ValueError('positive replay disagreement')
    old=read(EARLIER/key/'audit-suffix.json')
    recent=read(EARLIER/key/'recent.json')
    if old['sites']!=ident or set(old['winners']['recent'])!=winners(policies['near1']):
        raise ValueError('E33 coverage drift')
    # Check all prior accepted and rejected scripts individually, even at solved sites.
    for i,batch in policies['near1'].items():
        if Counter(v and v[0] for v in batch)!=Counter(recent['slots'][str(i)]):
            raise ValueError('E33 slate drift')
        for v in batch:
            if v and v[1]['why']!=read(EARLIER/key/'checks'/(v[0]+'.json'))['first']['why']:
                raise ValueError('E33 verification drift')
    base=set(old['baseline'])
    union=set(old['union'])
    out=dict(sites=ident,suffix=Counter(checks.values()),base=len(base),union=len(union),arms={},pairs={})
    for tag,p in policies.items():
        result=out['arms'][tag]=dict(score(p,base),beyond=len(winners(p)-union),
            counts=read(folder/(tag+'.json'))['counts'],verified=sorted(winners(p)))
        result['extra_curve']=[len(winners(p,k)-base) for k in (1,2,4,8)]
        for control in ('near1','all1','near'+tag[-1]):
            if control==tag:
                continue
            ref=policies[control]
            out['pairs'][tag+' vs '+control]=dict(slots=compare(sites,winners(p),winners(ref)),
                first=compare(sites,winners(p,1),winners(ref,1)),calls=matched(p,ref,sites,base))
    atomic(folder/'report.json',json.dumps(out,indent=2))
    print(key,ident,out['suffix'],{k:v['prefix'] for k,v in out['arms'].items()})


if __name__=='__main__':
    run(sys.argv[1])
