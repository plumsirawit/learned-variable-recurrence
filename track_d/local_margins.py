"""Supplementary E24/E30 coverage outside the same-file retrieval union."""
import json
import sys
from .control import start,atomic,blocked
from .local_retrieval import OUT
from .restarts import support,read,digest
from .restart_decode import plans
from .restart_report import load,policy,winners,score


def margins(seed,j,family):
    start()
    tasks,base=support()
    ids={b:[i for k,(i,r,p,o) in tasks.items() if k.startswith(b)] for b in 'rs'}
    rec=read(OUT/'main/audit-suffix.json')
    if (set(rec['baseline'])!=base or set(rec['outcomes'])!={'verified'} or
        rec['sites']!=digest([digest(r,p) for k,(i,r,p,o) in tasks.items() if k.startswith('r')])):
        raise ValueError('panel drift')
    named,_=load('names',tasks)
    earlier=base.union(*(winners(policy(named,ids[b],b)) for b in 'rs'))
    union=earlier.union(rec['union'])
    if len(earlier)!=77:
        raise ValueError('control mismatch')
    out=dict(earlier=len(earlier),union=len(union),arms={})
    if family=='e24':
        trials=[q for q in plans(seed) if q[0].endswith('-'+str(j))]
    elif family=='e30':
        from .curriculum_draws import plans as extended
        trials=extended(seed,j)
    else:
        raise ValueError('family')
    for tag,_,_ in trials:
        if blocked():
            raise SystemExit('paused')
        slots,_=load(tag,tasks)
        info={}
        for b in 'rs':
            p=policy(slots,ids[b],b)
            w=winners(p)
            info[b]=dict(total=len(w),over_prior=len(w-earlier),over_union=len(w-union),
                         calls=score(p,union)['calls'])
        out['arms'][tag]=info
    atomic(OUT/f'{family}-{seed}-{j}.json',json.dumps(out))
    print(family,seed,j,len(union),[(a,r['r']['over_union']) for a,r in out['arms'].items()],flush=True)


if __name__=='__main__':
    for seed in (29,41):
        for j in (0,1):
            margins(seed,j,sys.argv[1])
