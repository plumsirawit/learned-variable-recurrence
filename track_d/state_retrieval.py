"""E44. Select the next arguments using either the initial or the changed state."""
from collections import Counter
import json
import sys
from .control import ROOT,start,blocked,atomic
from .kernel_actions import OUT as SOURCE,TRAINING,prepared,actions
from .kernel_transitions import diagnose
from .lean_workers import LeanPool
from .local_audit import check
from .local_retrieval import propose
from .paired_reports import compare
from .premise_groups import exact,groups,reconstruct
from .restart_report import score,winners
from .restarts import read,digest,candidate,study

OUT=ROOT/'state-retrieval'
CUTS=(1,2,4,8)


def unique(slots,goals):
    seen=set()
    for j,s in enumerate(slots):
        v=goals.get(s) if s else None
        if isinstance(v,list) and len(v)==1 and v[0].count('⊢')==1 and v[0] not in seen:
            seen.add(v[0])
            yield j,v[0]


def continuations(r,p,models):
    arms=actions(r,p,models)
    mixed=[z for pair in zip(arms['apply-full'][:4],arms['simp-full'][:4],strict=True) for z in pair]
    names=propose(r,p,0)[1]
    return dict(mixed=mixed,group=groups(exact(r['goal'],names),4))


def build(key):
    rows,identity,_,wide,props=prepared(key)
    src=SOURCE/key
    proof=read(src/'report.json')
    gate=read(SOURCE/(key+'-states')/'complete.json')
    diag=read(SOURCE/(key+'-states')/'report.json')
    if (proof['training']!=TRAINING or diag['sites']!=identity or
        any(d['sites']!=identity or d['actions']!=digest(props) for d in (proof,gate))):
        raise ValueError('E43 changed')
    models=read(SOURCE/'training.json')['models']
    tags=('apply-full','simp-full')
    by={k:read(src/(k+'.json'))['slots'] for k in tags}
    base=set(wide['arms']['all4']['verified'])|set(read(ROOT/'local-retrieval'/key/'audit-suffix.json')['union'])
    if len(base)!=proof['wide']:
        raise ValueError('portfolio drift')
    base.update(*(proof['arms'][tag]['wins'] for tag in tags))
    counts={k:Counter() for k in tags}
    entries=[]
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('paused')
        folder=SOURCE/(key+'-states')
        if not (folder/f'{i}.json').exists():
            raise ValueError('absent open-state audit')
        ids,data=diagnose(folder,i,r,p,{tag:d[str(i)] for tag,d in props.items()})
        if data['signature']!=gate['signatures'][i]:
            raise ValueError('E43b state drift')
        for tag in tags:
            if ids[tag]!=by[tag][str(i)]:
                raise ValueError('action drift')
            if i in proof['arms'][tag]['wins']:
                continue
            names=ids[tag]
            keep=list(unique(names,data['goals']))
            counts[tag]['raw']+=sum(len(list(unique([s],data['goals']))) for s in names)
            counts[tag]['roots']+=bool(keep)
            counts[tag]['branches']+=len(keep)
            for j,goal in keep:
                opener=props[tag][str(i)][j]
                if candidate((i,r,p,''),opener)[0]!=names[j] or data['status'][names[j]]!='changed':
                    raise ValueError('opening mismatch')
                entries.append((i,tag,j,goal,opener))
    signature=digest(identity,TRAINING,entries)
    tasks={}
    slates={k+'-'+z:{} for k in ('mixed','group') for z in ('root','state')}
    for n,(i,tag,j,goal,opener) in enumerate(entries):
        if blocked():
            raise SystemExit('paused')
        r,p=rows[i]
        tasks[str(n)]=(n,r,p,opener)
        for mode,q in [('root',r),('state',dict(r,goal=goal))]:
            for a,v in continuations(q,p,models).items():
                slates[a+'-'+mode][str(n)]=v
    return rows,signature,entries,tasks,slates,base,counts


def run(key):
    start()
    rows,signature,entries,tasks,slates,base,counts=build(key)
    folder=OUT/key
    jobs={}
    policies={}
    for tag,acts in slates.items():
        if not (folder/(tag+'.json')).exists():
            study(tag,tasks,acts,folder,panels=[signature])
        policies[tag]=reconstruct(folder,tag,acts,tasks,signature,jobs)
    (folder/'suffix').mkdir(exist_ok=True)
    with LeanPool(max_workers=5) as pool:
        status=Counter(dict(pool.map(lambda item:check(folder,item),jobs.items())).values())
    if status['verified']!=len(jobs):
        raise ValueError('suffix mismatch')
    def roots(policy,k):
        return {entries[j][0] for j in winners(policy,k)}
    sites={i:r for i,(r,p) in enumerate(rows)}
    out=dict(signature=signature,branches=len(entries),sites=len({v[0] for v in entries}),counts=counts,
             base=len(base),suffix=status,arms={},pairs={})
    for tag,pol in policies.items():
        w=roots(pol,8)
        out['arms'][tag]=dict(branch_budget=score(pol,set()),root_curve=[len(roots(pol,k)) for k in CUTS],
                              extra=sorted(w-base),wins=sorted(w),outcomes=read(folder/(tag+'.json'))['counts'],
                              families={a:len({entries[j][0] for j in winners(pol) if entries[j][1]==a}) for a in counts})
    for ranker in ('mixed','group'):
        a,b=policies[ranker+'-state'],policies[ranker+'-root']
        shared={s[0] for j in a for s in a[j] if s and s in b[j]}
        out['pairs'][ranker]=dict(common=len(shared),changed_order=sum(a[j]!=b[j] for j in a),
                                  by_slots={k:compare(sites,roots(a,k),roots(b,k)) for k in CUTS})
    atomic(folder/'report.json',json.dumps(out,indent=2))
    print(key,counts,status,{k:v['root_curve'] for k,v in out['arms'].items()})


if __name__=='__main__':
    run(sys.argv[1])
