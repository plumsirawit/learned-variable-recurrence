"""E29b replay and within-seed, file-clustered paired comparisons."""
import json
import sys

from .capacity_panel import PANEL, FIXED
from .capacity_report import phase, read, extract, summarize
from .control import start, atomic, blocked
from .cpu_decode import launch
from .joint_eval import support
from . import joint_fit as joint
from . import kernel_fit as kernel
from .kernel_fit import OUT, SEEDS, MODES, DIGEST, check, name, inputs
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .replication_report import interval
from .transfer_eval import scores
from .transition import CACHE, audit


def study(size,seed):
    tag=f'kernel-{size}-{seed}'
    meta,bundle=inputs(seed,'cpu')
    if (OUT/(tag+'.done')).read_text()!=DIGEST[seed]:
        raise ValueError('missing receipt')
    runs={m:name(size,seed,m) for m in MODES}
    for mode in MODES:
        check(size,seed,mode,meta)
    if not (REC/tag/'whole.json').exists():
        launch(list(runs.values()),'kernel')
        evaluate(tag,runs,meta,bundle['draws'],schedule=joint.schedule('broad'))
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,support())
    atomic(OUT/(tag+'.eval'),DIGEST[seed])


def report():
    sites=dict(enumerate(read(PANEL/'sites.json')))
    decls=[r['decl'] for r,p in support()]
    _,controls=phase('controls')
    base=set.union(*(summarize(extract(controls,k))[1]['combined'] for k in FIXED))
    base.update(read(PANEL/'finisher/summary.json')['solved'])
    if len(base)!=74:
        raise ValueError('changed controls')
    out={}
    for seed in SEEDS:
        info=read(OUT/f'{seed}.json')
        prior=read(joint.OUT/f'{seed}.json')
        arms,events={},{}
        pairs=[]
        for size in ('pilot','large'):
            for m in ('broad',*MODES):
                if blocked():
                    raise SystemExit('paused')
                family=joint if m=='broad' else kernel
                meta=prior if family==joint else info
                tag=('joint' if family==joint else 'kernel')+f'-{size}-{seed}'
                if (family.OUT/(tag+'.eval')).read_text()!=meta['sha256']:
                    raise ValueError('changed evaluation')
                family.check(size,seed,m,meta)
                key=size+'-'+m
                arms[key],events[key]=scores(tag,family.name(size,seed,m),base,decls,joint.schedule('broad'))
            pairs.extend((size+'-'+a,size+'-'+b) for a,b in [('fixed','broad'),('expanded','fixed'),('expanded','broad')])
        pairs.extend(('large-'+m,'pilot-'+m) for m in ('broad',*MODES))
        effects={}
        for x,y in pairs:
            if blocked():
                raise SystemExit('paused')
            d={}
            for metric in ('applicable','changed','direct','combined','strict','strict_new'):
                a,b=events[x][metric],events[y][metric]
                d[metric]=dict(delta=len(a)-len(b),gained=len(a-b),lost=len(b-a),interval_pp=interval(sites,a,b))
            effects[x+' vs '+y]=d
        out[seed]=dict(arms=arms,effects=effects)
    return out


if __name__=='__main__':
    start()
    if sys.argv[1:] == ['report']:
        print(json.dumps(report(),indent=2))
    else:
        study(sys.argv[1],int(sys.argv[2]))
