"""E58. Compare E46 L replacements with selected and unselected human actions."""
import json
import sys
from . import context_check as prior
from .context_draws import FROZEN
from .control import start,atomic
from .label_fit import OUT,ARMS,BIND,view,tag,support,plans
from .local_audit import check
from .local_retrieval import panel
from .paired_reports import compare
from .premise_groups import reconstruct
from .restart_decode import read_batches
from .restart_report import winners,matched
from .restarts import read,digest

SIGNATURE=digest(BIND,FROZEN)


def generated(label,size,seed,arm,j,data):
    plan=plans(size,seed)
    if read(OUT/f'labeldraw-{size}-{seed}.done')!=[list(v) for v in plan]:
        raise ValueError('missing receipt')
    name=tag(label,size,seed,arm,j)
    _,run,base=next(p for p in plan if p[0]==name)
    tasks={k:(int(k),r,p,'') for k,(r,p) in view(name,data).items()}
    return read_batches(name,tasks,run,base,OUT)


def main(label,seed):
    start()
    path=OUT/label/f'report-{seed}-0.json'
    if not path.exists():
        prior.verify(label,seed,0,arms=ARMS,output=OUT,signature=SIGNATURE,generate=generated,make_tag=tag)
    controls=read(path)
    base=read(prior.OUT/label/f'report-{seed}-0.json')
    data,keys=support()
    rows=panel(label)
    sites={i:r for i,(r,p) in enumerate(rows)}
    ident=digest([digest(r,p) for r,p in rows])
    tasks={k:(int(k),*rows[int(k)],'') for k in keys}
    symbol,group,portfolio=prior.controls(label,ident)
    result=dict(identity=ident,inputs=SIGNATURE,seed=seed,arms={},pairs={},audits={})
    for size in prior.SIZES:
        pol={}
        for arm in (*ARMS,'verified'):
            if arm=='verified':
                src,fn,nm,report,choice,key=prior.OUT,prior.generated,prior.tag,base,'L',FROZEN
            else:
                src,fn,nm,report,choice,key=OUT,generated,tag,controls,arm,SIGNATURE
            if (report['inputs']!=key or report['identity']!=ident or report['seed']!=seed or report['j']!=0
                or set(report['suffix'])!={'verified'}):
                raise ValueError('incompatible verification')
            jobs={}
            acts,gen=fn(label,size,seed,choice,0,data)
            folder=src/label
            p=pol[arm]=reconstruct(folder,nm(label,size,seed,choice,0),acts,tasks,ident,jobs)
            z=report['arms'][size+'-'+choice]
            if (sorted(winners(p))!=z['wins'] or z['generation']!=gen or
                z['extra_portfolio']!=len(winners(p)-portfolio)):
                raise ValueError('policy drift')
            for k,v in jobs.items():
                if not (folder/'suffix'/(k+'.json')).exists() or check(folder,(k,v))!=(k,'verified'):
                    raise ValueError('missing cold check')
            result['arms'][size+'-'+arm]=z
            result['audits'][size+'-'+arm]=len(jobs)
        for x,y in [('verified','same'),('same','uniform'),('verified','uniform')]:
            a,b=pol[x],pol[y]
            result['pairs'][size+'-'+x+' vs '+size+'-'+y]=dict(
                first=compare(sites,winners(a,1),winners(b,1)),slots=compare(sites,winners(a),winners(b)),
                calls=matched(a,b,sites,symbol),outside=compare(sites,winners(a)-portfolio,winners(b)-portfolio))
    print({k:v['prefix'] for k,v in result['arms'].items()})
    atomic(OUT/label/f'combined-{seed}.json',json.dumps(result,indent=2))


if __name__=='__main__':
    main(sys.argv[1],int(sys.argv[2]))
