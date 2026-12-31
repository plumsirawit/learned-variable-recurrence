"""E24. Compare capped slots, successful scripts and common unique-call budgets."""
import json
import sys
from .control import start, blocked
from .names import simp
from .paired_reports import compare
from .restarts import OUT,FIRST,SECOND,digest,support,read,candidate,verify
from .restart_decode import plans,generated


def load(tag,tasks):
    data=read(OUT/(tag+'.json'))
    if tag=='names':
        actions={k:[t for t,_ in simp(r,i)] for k,(i,r,p,o) in tasks.items()}
        stats={}
    else:
        actions,stats=generated(tag,tasks)
    if data['tag']!=tag or data['panels']!=[FIRST,SECOND] or data['actions']!=digest(actions):
        raise ValueError('stale report')
    slots={}
    for k,task in tasks.items():
        if blocked():
            raise SystemExit('stopped')
        slots[k]=[]
        for t,saved in zip(actions[k],data['slots'][k],strict=True):
            v=candidate(task,t)
            if (v[0] if v else None)!=saved:
                raise ValueError('candidate drift')
            if v and not (OUT/'checks'/(v[0]+'.json')).exists():
                raise ValueError('missing receipt')
            slots[k].append((v[0],verify(v)) if v else None)
    return slots,stats


def policy(slots,ids,branch):
    return {i:slots[branch+str(i)] for i in ids}


def merge(a,b):
    return {i:[v for pair in zip(a[i][:4],b[i][:4],strict=True) for v in pair] for i in a}


def calls(slots):
    seen=set()
    used=[]
    for v in slots:
        if v and v[0] not in seen:
            seen.add(v[0])
            used.append(v[1])
    return used


def winners(policy,limit=8):
    return {i for i,v in policy.items() if any(c['why']=='verified' for c in calls(v[:limit]))}


def matched(a,b,sites,ctrl):
    if set(a)!=set(b) or set(a)!=set(sites):
        raise ValueError('unequal sites')
    totals=0
    x,y=set(),set()
    for i in a:
        aa,bb=calls(a[i]),calls(b[i])
        n=min(len(aa),len(bb))
        totals+=n
        for arm,dest in ((aa,x),(bb,y)):
            if any(c['why']=='verified' for c in arm[:n]):
                dest.add(i)
    return dict(calls=totals,x=len(x),y=len(y),x_new=len(x-ctrl),y_new=len(y-ctrl),effect=compare(sites,x,y))


def score(policy,base):
    checks=replays=first=again=early=early_n=0
    for v in policy.values():
        allcalls=calls(v)
        checks+=len(allcalls)
        replays+=sum(r['repeat_s']>0 for r in allcalls)
        first+=sum(r['check_s'] for r in allcalls)
        again+=sum(r['repeat_s'] for r in allcalls)
        for r in allcalls:
            early_n+=1
            early+=r['check_s']+r['repeat_s']
            if r['why']=='verified':
                break
    return dict(prefix=[len(winners(policy,n)) for n in (1,2,4,8)],
                extra=len(winners(policy)-base),calls=checks,replays=replays,
                seconds=first,replay_seconds=again,early_calls=early_n,early_seconds=early)


def report(seeds):
    tasks,base=support()
    ids={b:[i for k,(i,r,p,o) in tasks.items() if k.startswith(b)] for b in 'rs'}
    sites={b:{i:tasks[b+str(i)][1] for i in ids[b]} for b in 'rs'}
    names,_=load('names',tasks)
    control={b:policy(names,ids[b],b) for b in 'rs'}
    ctrl=base|winners(control['r'])|winners(control['s'])
    out=dict(fixed=len(base),union=len(ctrl),names={b:score(control[b],base) for b in 'rs'},
             arms={},pairs={},strategies={})
    for seed in seeds:
        policies={}
        for tag,run,rand in plans(seed):
            slots,generation=load(tag,tasks)
            x={b:policy(slots,ids[b],b) for b in 'rs'}
            policies[tag]=x
            out['arms'][tag]=dict(generation=generation,**{b:score(x[b],ctrl) for b in 'rs'})
        for tag,x in policies.items():
            size,arm,s,j=tag.split('-')
            if j!='0':
                continue
            for b in 'rs':
                first=x[b]
                second=policies[f'{size}-{arm}-{s}-1'][b]
                other=policies[f'{"pilot" if size=="large" else "large"}-{arm}-{s}-0'][b]
                alt=policies[f'{size}-{"C" if arm=="T" else "T"}-{s}-0'][b]
                for label,p in [('restart',merge(first,second)),('sizes',merge(first,other)),
                                ('curricula',merge(first,alt))]:
                    out['strategies'][tag+'-'+b+'-'+label]=dict(score=score(p,ctrl),
                        vs_first=matched(p,first,sites[b],ctrl))
            root={i:x['r'][i] for i in ids['s']}
            mix=merge(root,x['s'])
            out['strategies'][tag+'-state']=dict(root=score(root,ctrl),mix=score(mix,ctrl),
                    state_vs_root=matched(x['s'],root,sites['s'],ctrl),
                    mix_vs_root=matched(mix,root,sites['s'],ctrl))
        for size in ('pilot','large'):
            for j in (0,1):
                for b in 'rs':
                    a=policies[f'{size}-C-{seed}-{j}'][b]
                    t=policies[f'{size}-T-{seed}-{j}'][b]
                    out['pairs'][f'{size}-{seed}-{j}-{b}']=dict(
                        slots=compare(sites[b],winners(a),winners(t)),
                        calls=matched(a,t,sites[b],ctrl))
        for arm in 'TC':
            for j in (0,1):
                for b in 'rs':
                    l=policies[f'large-{arm}-{seed}-{j}'][b]
                    p=policies[f'pilot-{arm}-{seed}-{j}'][b]
                    out['pairs'][f'{arm}-{seed}-{j}-{b}']=dict(
                        slots=compare(sites[b],winners(l),winners(p)),
                        calls=matched(l,p,sites[b],ctrl))
    return out


if __name__=='__main__':
    start()
    print(json.dumps(report([int(v) for v in sys.argv[1:]]),indent=2))
