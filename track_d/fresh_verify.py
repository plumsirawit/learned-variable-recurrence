"""E61. Training-only acquisition and distinctness after confirmed control failures."""
from collections import Counter
import json
import sys
from .control import start,blocked,atomic
from .fresh_draw import generated,panel,OUT,SIZES,SEEDS,PANEL,load,digest
from .fresh_panel import prefix,admissible,alphabet,make_job,check_jobs,LeanPool


def summarize(tasks,records):
    actions=Counter()
    files=Counter()
    families=Counter()
    multiplicity=Counter()
    hist=Counter()
    slots=Counter()
    wins=set()
    greedy=set()
    for k,v in records.items():
        r,_,h=tasks[k]
        if len(v)!=8:
            raise ValueError('short slate')
        successes=set()
        n=0
        for i,(t,status) in enumerate(v):
            slots[status]+=1
            if status=='verified':
                if t in (r['action'],h):
                    raise ValueError('control drift')
                wins.add(k)
                if i==0:
                    greedy.add(k)
                n+=1
                successes.add(t)
        if successes:
            files[r['file']]+=1
            actions.update(successes)
            families.update(t.split()[0] for t in successes)
        multiplicity[n]+=1
        hist[len(successes)]+=1
    if list(records)!=list(tasks):
        raise ValueError('support drift')
    return dict(sites=len(tasks),successful=len(wins),greedy=len(greedy),extra=len(wins-greedy),
                strings=len(actions),pairs=sum(actions.values()),files=len(files),families=families,
                frequency=multiplicity,unique=hist,slots=slots,three_common=sum(v for _,v in actions.most_common(3)),
                max_file=max(files.values(),default=0),eligible=(len(wins)>=50 and len(files)>=20
                                  and len(actions)>=20 and len(families)>=2))


def study(size,seed):
    start()
    tasks=panel()
    slates,gen=generated(size,seed,tasks)
    a=alphabet()
    report={}
    usage=Counter()
    keys=list(tasks)
    with LeanPool(5) as pool:
        for off in range(0,len(keys),128):
            if blocked():
                raise SystemExit('paused')
            jobs={}
            sources={}
            scripts={}
            for k in keys[off:off+128]:
                r,c,h=tasks[k]
                p=prefix(r)
                seq=scripts[k]=[]
                for t in slates[k]:
                    if not admissible(r,a,t):
                        seq.append((t,None))
                        continue
                    job=make_job(r,p,t)
                    jobs[job[0]]=job
                    sources[job[0]]=r
                    seq.append((t,job[0]))
            usage['new']+=sum(not (OUT/'checks'/(s+'.json')).exists() for s in jobs)
            v=check_jobs(jobs,sources,pool)
            usage['checks']+=len(v)
            usage['first_s']+=sum(d['check_s'] for d in v.values())
            usage['repeat_s']+=sum(d['repeat_s'] for d in v.values())
            for k,seq in scripts.items():
                report[k]=[(t,v[s]['why'] if s else 'excluded') for t,s in seq]
            print(size,seed,len(report),usage,flush=True)
    stats=summarize(tasks,report)
    print(stats)
    atomic(OUT/f'verified-{size}-{seed}.json',json.dumps(dict(panel=PANEL,stats=stats,usage=usage,
           generation=gen,actions=digest(slates),records=report)))


def combine():
    start()
    tasks=panel()
    wins={}
    union=set()
    for size in SIZES:
        for seed in SEEDS:
            key=f'{size}-{seed}'
            d=load(OUT/f'verified-{key}.json')
            slate,gen=generated(size,seed,tasks)
            stats=summarize(tasks,d['records'])
            if (d['panel']!=PANEL or json.loads(json.dumps(stats))!=d['stats'] or
                d['generation']!=gen or d['actions']!=digest(slate)):
                raise ValueError('summary drift')
            successes=wins[key]=set()
            for k,rows in d['records'].items():
                if [t for t,v in rows]!=slate[k]:
                    raise ValueError('incorrect actions')
                for t,v in rows:
                    if v!='verified':
                        continue
                    r=tasks[k][0]
                    s=make_job(r,prefix(r),t)[0]
                    rec=load(OUT/'checks'/(s+'.json'))
                    if (rec['key']!=s or any(rec[a]['why']!='verified' for a in ('first','again'))
                        or load(OUT/'suffix'/(s+'.json'))['result']['why']!='verified'):
                        raise ValueError('lost proof receipt')
                    successes.add(k)
                    union.add((k,t))
    result=dict(roots=len(set.union(*wins.values())),pairs=len(union),actions=len({t for k,t in union}),
                shared={a+' '+b:len(x&wins[b]) for a,x in wins.items() for b in wins if b>a})
    print(result)
    atomic(OUT/'combined.json',json.dumps(result,indent=2))


if __name__=='__main__':
    if sys.argv[1]=='combine':
        combine()
    else:
        study(sys.argv[1],int(sys.argv[2]))
