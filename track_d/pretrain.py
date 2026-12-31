"""E20 controlled tuning and independent paired replication of T and C."""
from itertools import product
import json
import math
import sys
import torch

from .capacity import PARAMS, remaining
from .control import ROOT, start, atomic
from .density_data import OUT as SCHEDULE, prepare
from .density_fit import inputs
from .gpu_fit import Guard
from .mixed import check_lock, pids
from .recipe_data import BATCH, STEPS, PHASE
from .recipe_fit import train

OUT = ROOT/'pretrain'
GRID = (3,6,10)
KEYS = tuple(product(('pilot','large'),'TC'))
GROUPS = ('tune3','tune6','confirm29','reference','confirm41')


def name(size,arm,seed,rate):
    if seed==17 and rate==10:
        return f'recipe-{size}-{arm}'
    if seed==29 and rate==10 and size=='pilot':
        return f'density-29-{arm}'
    return f'pretrain-{size}-{arm}-{seed}-{rate}'


def read(p):
    return json.loads(p.read_text())


def check(spec):
    size,arm,seed,rate = spec
    run = name(*spec)
    m = read(ROOT/run/'summary.json')
    meta = read(SCHEDULE/f'{seed}.json')
    data = meta['source'] if run.startswith('recipe-') else meta['sha256']
    if (m['step']!=STEPS or m['phase']!=PHASE or m['contended'] or
        m['positions']!=BATCH*512*STEPS or m['params']!=PARAMS[size] or
        m['objective']!=arm or m['seed']!=seed or m['data_sha256']!=data or
        m['alphabet']!=meta['alphabet'] or m['lr']!=rate/10000 or
        m['targets']!=sum(r['targets'] for r in meta['draws'][arm]) or
        not math.isfinite(m['records'][-1]['cal']) or m['records'][-1]['step']!=STEPS):
        raise ValueError('invalid fit '+run)
    return m


def selection():
    scores = {}
    for size,a in KEYS:
        scores[size+'-'+a] = {str(r):check((size,a,17,r))['records'][-1]['cal'] for r in GRID}
    chosen = {k:min(GRID,key=lambda r:(vals[str(r)],r)) for k,vals in scores.items()}
    return dict(cal=scores,chosen=chosen)


def freeze():
    OUT.mkdir(exist_ok=True)
    path = OUT/'selection.json'
    result = selection()
    if path.exists():
        if read(path)!=result:
            raise ValueError('selection drift')
    else:
        atomic(path,json.dumps(result,indent=2))
    print(result,flush=True)
    return result['chosen']


def selected(seed, rates):
    return [(size,a,seed,rates[size+'-'+a]) for size,a in KEYS]


def fits(group,rates=None):
    if group not in GROUPS:
        raise ValueError(group)
    if group.startswith('tune'):
        return [(s,a,17,int(group[-1])) for s,a in KEYS]
    if group=='reference':
        return [('large',a,29,10) for a in 'TC' if rates['large-'+a]!=10]
    seed = int(group[-2:])
    return [spec for spec in selected(seed,rates) if name(*spec).startswith('pretrain-')]


def execute(group):
    start()
    check_lock()
    if pids():
        raise SystemExit('occupied')
    guard = Guard(min(remaining(),1550))
    if guard.stop() or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('coordination or GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    OUT.mkdir(exist_ok=True)
    tasks = fits(group,None if group.startswith('tune') else freeze())
    if not tasks:
        raise ValueError('empty ticket')
    meta,bundle = inputs(tasks[0][2],'cuda')
    for spec in tasks:
        size,a,seed,r = spec
        if guard.stop() or seed!=meta['seed']:
            raise SystemExit('interrupted or wrong schedule')
        train(size,a,bundle,meta,guard,seed=seed,run=name(*spec),peak=r/10000)
        check(spec)
        torch.cuda.empty_cache()
    atomic(OUT/(group+'.done'),json.dumps(tasks))


def preflight():
    start()
    OUT.mkdir(exist_ok=True)
    if not (SCHEDULE/'41.pt').exists():
        prepare(41)
    from .density_audit import audit
    audit(41)
    for size,a in KEYS:
        check((size,a,17,10))
    print('reference fits and schedules verified')


if __name__=='__main__':
    start()
    mode = sys.argv[1]
    if mode=='prepare':
        preflight()
    elif mode=='select':
        freeze()
    elif mode=='references':
        print(len(fits('reference',read(OUT/'selection.json')['chosen'])))
    elif mode.startswith('pretrain-'):
        execute(mode.removeprefix('pretrain-'))
    else:
        raise ValueError('bad scenario')
