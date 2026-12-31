"""E59b. Measure lower-rate transfer at the original exposure and fixed panels."""
import json
import sys
from .action_support import controls
from .control import start,atomic,blocked
from .cpu_decode import launch
from .dense_boundary import measure,support
from .paired_reports import compare
from .prospective import choose,run
from .prospective_report import results
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .recipe_report import trajectory
from .tail_fit import OUT,SCHEDULE,PARAMS,inputs,check,name,ref
from .transition import CACHE,audit


def study(seed):
    start()
    meta,b=inputs(seed,'cpu')
    rows=support()
    runs={size:name(size,seed,'broad') for size in PARAMS}
    tag='tailrate-'+str(seed)
    for size,key in runs.items():
        m=check(size,seed,'broad',meta)
        if (OUT/(key+'.done')).read_text()!=m['dense_parent']:
            raise ValueError('unconfirmed fit')
    if not (REC/tag/'whole.json').exists():
        launch(list(runs.values()),'kernel')
        evaluate(tag,runs,meta,{s:b['draws']['broad'] for s in runs},schedule=SCHEDULE)
    del b
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,rows)
    further=choose(quiet=True)
    run(further,tag)
    output={}
    for label,sample in [('main',rows),('additional',further)]:
        if blocked():
            raise SystemExit('paused')
        base=controls(label)
        sites={i:r for i,(r,p) in enumerate(sample)}
        arms,ev={},{}
        if label=='main':
            for size,key in runs.items():
                for cond,t,n in [('low',tag,key),('base',f'longfit-{size}-{seed}',ref.name(size,seed,'broad'))]:
                    k=size+'-'+cond
                    arms[k],ev[k]=measure(t,n,base,sample)
                    arms[k]['curve']=trajectory(n,SCHEDULE)
        else:
            for cond,t,options in [('low',tag,['broad']),('base',f'exposure-{seed}',ref.ARMS)]:
                data,events=results(sample,t,[s+'-'+m for s in runs for m in options],base)
                for size in runs:
                    k=size+'-'+cond
                    arms[k]=data['arms'][size+'-broad']
                    e=ev[k]=events[size+'-broad']
                    e.update(strict=e['combined'],strict_new=e['new'])
        tests={}
        for a,b in [(s+'-low',s+'-base') for s in runs]+[('large-low','pilot-low')]:
            tests[a+' vs '+b]={k:compare(sites,ev[a][k],ev[b][k])
                              for k in ('applicable','changed','direct','strict','strict_new')}
        output[label]=dict(arms=arms,tests=tests)
        print(label,{k:len(v['strict']) for k,v in ev.items()})
    atomic(OUT/(tag+'.json'),json.dumps(output,indent=2))


if __name__=='__main__':
    study(int(sys.argv[1]))
