"""E20. Evaluate new fits only and leave earlier evidence immutable."""
import sys
from .capacity_panel import PANEL
from .control import start
from .density_fit import inputs
from .pretrain import selected, freeze, fits, name, check, read
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .transition import CACHE, audit, roots
from .data import sha


def plans(seed,choice):
    result = {}
    for size,a,s,r in selected(seed,choice):
        spec = size,a,s,r
        run = name(*spec)
        tag = f'pretrain-{seed}'
        if run.startswith('recipe-'):
            tag = 'recipe-'+size
        if run.startswith('density-'):
            tag = 'density-29'
        result[(size,a)] = (tag,spec)
    if seed==29:
        for spec in fits('reference',choice):
            result['large-ref',spec[1]] = ('pretrain-29-ref',spec)
    return result


def study(seed):
    start()
    if seed not in (17,29,41):
        raise ValueError('seed')
    choice = freeze()
    meta,bundle = inputs(seed,'cpu')
    plan = plans(seed,choice)
    for tag in sorted({t for t,s in plan.values() if t.startswith('pretrain-')}):
        runs,draws = {},{}
        for (size,arm),(t,spec) in plan.items():
            if tag==t:
                check(spec)
                k = size+'-'+arm
                runs[k] = name(*spec)
                draws[k] = bundle['draws'][arm]
        if not (REC/tag/'whole.json').exists():
            evaluate(tag,runs,meta,draws)
        if not (CACHE/(tag+'.json')).exists():
            rows = roots()
            if read(PANEL/'sites.json')!=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()))
                                          for r,p in rows]:
                raise ValueError('site drift')
            audit(tag,rows)


if __name__=='__main__':
    study(int(sys.argv[1]))
