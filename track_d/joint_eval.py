"""E23. Frozen greedy readout and paired effects for complete groups only."""
import json
import sys
from .capacity_panel import PANEL, roots, FIXED
from .capacity_report import phase, read, extract, summarize
from .control import atomic, start
from .data import sha
from .disjoint import OUT
from .joint_fit import SEEDS, inputs, name, schedule, check
from .pretrain import selection, name as reference
from .pretrain_eval import plans
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .replication_report import interval
from .transfer_eval import scores
from .transition import CACHE, audit


def support():
    rows=roots()
    if read(PANEL/'sites.json')!=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()))
                                 for r,p in rows]:
        raise ValueError('site drift')
    return rows


def group(size,seed):
    if seed not in SEEDS or size not in ('pilot','large','long'):
        raise ValueError('invalid size or seed')
    width='pilot' if size=='long' else size
    modes=['long'] if size=='long' else ['repeat','narrow','broad']
    runs={mode:name(width,seed,mode) for mode in modes}
    return f'joint-{size}-{seed}',width,runs


def study(size,seed):
    tag,width,runs=group(size,seed)
    meta,bundle=inputs(seed,'cpu')
    for mode in runs:
        check(width,seed,mode,meta)
    rows=support()
    if not (REC/tag/'whole.json').exists():
        evaluate(tag,runs,meta,bundle['draws'],schedule=schedule(next(iter(runs))))
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,rows)
    atomic(OUT/(tag+'.eval'),meta['sha256'])


def comparisons(extended):
    for size in ('pilot','large'):
        for a,b in [('repeat','short'),('narrow','repeat'),('broad','narrow'),('broad','repeat')]:
            yield size+'-'+a,size+'-'+b
    for mode in ('repeat','narrow','broad'):
        yield 'large-'+mode,'pilot-'+mode
    if extended:
        yield 'large-broad','pilot-long'
        yield 'pilot-long','pilot-broad'


def report(extended):
    sites=dict(enumerate(read(PANEL/'sites.json')))
    decls=[row['decl'] for row,p in support()]
    _,controls=phase('controls')
    base=set.union(*(summarize(extract(controls,k))[1]['combined'] for k in FIXED))
    base.update(read(PANEL/'finisher/summary.json')['solved'])
    rates=selection()['chosen']
    output=dict(extended=extended,controls=len(base),seeds={})
    for seed in SEEDS:
        meta=read(OUT/f'{seed}.json')
        arms,events={},{}
        for size in ('pilot','large'):
            tag,spec=plans(seed,rates)[size,'C']
            k=size+'-short'
            arms[k],events[k]=scores(tag,reference(*spec),base,decls)
        for size in (['pilot','large','long'] if extended else ['pilot','large']):
            tag,width,runs=group(size,seed)
            if (OUT/(tag+'.eval')).read_text()!=meta['sha256']:
                raise ValueError('changed evaluation')
            for mode,run in runs.items():
                check(width,seed,mode,meta)
                k=width+'-'+mode
                arms[k],events[k]=scores(tag,run,base,decls,schedule(mode))
        effects={}
        for x,y in comparisons(extended):
            delta={}
            for k in ('applicable','changed','direct','combined','strict','strict_new'):
                a,b=events[x][k],events[y][k]
                delta[k]=dict(delta=len(a)-len(b),gained=len(a-b),lost=len(b-a),
                              interval_pp=interval(sites,a,b))
            effects[x+' vs '+y]=delta
        output['seeds'][seed]=dict(arms=arms,effects=effects)
    return output


if __name__=='__main__':
    start()
    if sys.argv[1] in ('report','extended'):
        print(json.dumps(report(sys.argv[1]=='extended'),indent=2))
    else:
        study(sys.argv[1],int(sys.argv[2]))
