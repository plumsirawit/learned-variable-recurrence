"""E51. Same-panel diagnostics, strict completions and paired differences."""
import json
import sys
from . import joint_fit as joint,kernel_fit as kernel,obligation_fit as sub
from .capacity_panel import PANEL,FIXED
from .capacity_report import phase,read,summarize,extract
from .control import start,blocked,atomic
from .cpu_decode import launch
from .joint_eval import support
from .obligation_plan import OUT,SEEDS,MODE
from .paired_reports import compare
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .transfer_eval import scores
from .transition import CACHE,audit


def study(size,seed):
    tag=f'obligation-{size}-{seed}'
    meta,b=sub.inputs(seed,'cpu')
    if (OUT/(tag+'.done')).read_text()!=meta['sha256']:
        raise ValueError('unreceipted fit')
    sub.check(size,seed,MODE,meta)
    runs={MODE:sub.name(size,seed,MODE)}
    if not (REC/tag/'whole.json').exists():
        launch(list(runs.values()),'kernel')
        evaluate(tag,runs,meta,b['draws'],schedule=joint.schedule('broad'))
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,support())
    atomic(OUT/(tag+'.eval'),meta['sha256'])


def report():
    sites=dict(enumerate(read(PANEL/'sites.json')))
    decls=[r['decl'] for r,p in support()]
    _,ctrl=phase('controls')
    base=set.union(*(summarize(extract(ctrl,k))[1]['combined'] for k in FIXED))
    base.update(read(PANEL/'finisher/summary.json')['solved'])
    if len(base)!=74:
        raise ValueError('controls')
    result={}
    for seed in SEEDS:
        arms,events,effects={},{},{}
        families=[(joint,'joint','broad'),(kernel,'kernel','expanded'),(sub,'obligation',MODE)]
        for family,prefix,mode in families:
            info=read(family.OUT/f'{seed}.json')
            for size in ('pilot','large'):
                if blocked():
                    raise SystemExit('paused')
                tag=f'{prefix}-{size}-{seed}'
                if (family.OUT/(tag+'.eval')).read_text()!=info['sha256']:
                    raise ValueError('evaluation drift')
                family.check(size,seed,mode,info)
                key=f'{size}-{mode}'
                arms[key],events[key]=scores(tag,family.name(size,seed,mode),base,decls,joint.schedule('broad'))
        pairs=[(f'{s}-{MODE}',f'{s}-{m}') for s in ('pilot','large') for m in ('broad','expanded')]
        for a,b in pairs+[(f'large-{MODE}',f'pilot-{MODE}')]:
            effects[a+' vs '+b]={k:compare(sites,events[a][k],events[b][k])
                for k in ['applicable','changed','direct','strict','strict_new']}
        result[seed]=dict(arms=arms,effects=effects)
    atomic(OUT/'report.json',json.dumps(result,indent=2))


if __name__=='__main__':
    start()
    if sys.argv[1:] == ['report']:
        report()
    else:
        study(sys.argv[1],int(sys.argv[2]))
