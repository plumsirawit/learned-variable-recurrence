"""E41. Short C and repeated C sampled on the additional 512 development roots."""
from collections import Counter
import json
import sys
from .capacity import remaining
from .control import ROOT,start,blocked,atomic
from .curriculum_draws import plans as extended
from .decode import main as decode
from .lean_workers import LeanPool
from .local_audit import check
from .local_retrieval import OUT as LOCAL,panel
from .paired_reports import compare
from .premise_groups import reconstruct
from .restart_decode import plans as original,read_batches
from .restart_report import winners,score,matched
from .restarts import digest,study,read

OUT=ROOT/'repeat-check'
SITES='3835dbd0be4aee02f01ee81210d3ea15bb4028435163692a988c8c8d0438b145'


def support():
    rows=panel('additional')
    if len(rows)!=512 or digest([digest(r,p) for r,p in rows])!=SITES:
        raise ValueError('different sites')
    return {str(i):v for i,v in enumerate(rows)},list(map(str,range(len(rows))))


def plans(seed):
    base=[t for t in original(seed) if t[0].split('-')[1]=='C']
    plus=[t for j in range(2) for t in extended(seed,j) if t[0].split('-')[1]=='repeat']
    trials=base+plus
    if len({t[0] for t in trials})!=8 or len(trials)!=8:
        raise ValueError('bad grid')
    return trials


def cap(policy,n):
    if n not in (2,4):
        raise ValueError('invalid cap')
    result={}
    for i,seq in policy.items():
        seen=set()
        actions=result[i]=[]
        for v in seq:
            if v and v[0] not in seen:
                seen.add(v[0])
                actions.append(v)
                if len(actions)==n:
                    break
    return result


def comparisons(pols,sites,base,union):
    result={}
    for j in range(2):
        for arm,ref in [('pilot-repeat','pilot-C'),('large-repeat','large-C'),
                        ('large-repeat','pilot-repeat'),('large-C','pilot-C')]:
            a,b=pols[f'{arm}-{j}'],pols[f'{ref}-{j}']
            result[f'{arm} vs {ref} stream{j}']=dict(slots=compare(sites,winners(a),winners(b)),
                calls=matched(a,b,sites,base),portfolio=matched(a,b,sites,union),
                caps={n:compare(sites,winners(cap(a,n)),winners(cap(b,n))) for n in (2,4)})
    return result


def verify(seed,trials):
    if read(OUT/f'{seed}.done')!=[list(t) for t in trials]:
        raise ValueError('incomplete')
    rows,keys=support()
    tasks={k:(int(k),*rows[k],'') for k in keys}
    sites={int(k):rows[k][0] for k in keys}
    jobs={}
    rec=read(LOCAL/'additional/audit-suffix.json')
    base=set(rec['baseline'])
    union=set(rec['union'])
    if rec['sites']!=SITES or len(base)!=75 or len(union)!=97 or not base<=union:
        raise ValueError('control drift')
    arms={}
    pols={}
    for tag,run,draw in trials:
        if blocked():
            raise SystemExit('stopped')
        acts,stats=read_batches(tag,tasks,run,draw,OUT)
        if not (OUT/(tag+'.json')).exists():
            study(tag,tasks,acts,OUT,panels=[SITES])
        pol=reconstruct(OUT,tag,acts,tasks,SITES,jobs)
        arm=tag.replace(f'-{seed}-','-')
        pols[arm]=pol
        arms[arm]=dict(score(pol,base),beyond=len(winners(pol)-union),generation=stats,
                       counts=read(OUT/(tag+'.json'))['counts'],
                       caps={n:score(cap(pol,n),base) for n in (2,4)})
    (OUT/'suffix').mkdir(exist_ok=True)
    with LeanPool(max_workers=5) as pool:
        status=Counter(dict(pool.map(lambda item:check(OUT,item),jobs.items())).values())
    if set(status)!={'verified'}:
        raise ValueError('suffix disagreement')
    out=dict(arms=arms,pairs=comparisons(pols,sites,base,union),suffix=status,sites=SITES)
    atomic(OUT/f'{seed}.json',json.dumps(out,indent=2))


if __name__=='__main__':
    start()
    if sys.argv[1]=='preflight':
        print(len(support()[1]))
        for s in (29,41):
            print(s,plans(s))
    elif sys.argv[1]=='verify':
        seed=int(sys.argv[2])
        verify(seed,plans(seed))
    else:
        seed=int(sys.argv[1].removeprefix('repeatcheck-'))
        trials=plans(seed)
        decode(trials,budget=min(remaining(),960),support_fn=support,output=OUT)
        atomic(OUT/f'{seed}.done',json.dumps(trials))
