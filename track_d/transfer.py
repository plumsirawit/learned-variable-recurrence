"""E21b. Full-recipe width adjustment against E20 standard controls."""
import json
import math
import sys
import torch
from .capacity import remaining
from .control import ROOT, start, atomic
from .density_fit import inputs
from .gpu_fit import Guard
from .mixed import check_lock, pids
from .pretrain import GRID, OUT as REF, read, selection
from .recipe_data import STEPS
from .recipe_fit import train

OUT = ROOT/'transfer'


def name(seed,rate):
    return f'transfer-large-C-{seed}-{rate}'


def check(seed,rate,meta):
    m = read(ROOT/name(seed,rate)/'summary.json')
    if (m['step']!=STEPS or m['seed']!=seed or m['params']!=38236160 or
        m['data_sha256']!=meta['sha256'] or m['alphabet']!=meta['alphabet'] or
        m['contended'] or m['objective']!='C' or m['width_mode']!='transfer' or
        m['targets']!=sum(r['targets'] for r in meta['draws']['C']) or
        m['lr']!=rate/10000 or not math.isfinite(m['records'][-1]['cal'])):
        raise ValueError('invalid transfer fit')
    return m['records'][-1]['cal']


def decision():
    from .density_data import OUT as SCHEDULE
    ref = selection()
    if ref!=read(REF/'selection.json'):
        raise ValueError('changed reference')
    meta = read(SCHEDULE/'17.json')
    scores = {str(r):check(17,r,meta) for r in GRID}
    rate = min(GRID,key=lambda r:(scores[str(r)],r))
    standard = min(ref['cal']['large-C'].values())
    return dict(scores=scores,rate=rate,standard=standard,base=ref['chosen']['pilot-C'],
                confirm=scores[str(rate)]<=1.10*standard)


def freeze():
    result = decision()
    path = OUT/'selection.json'
    if path.exists() and read(path)!=result:
        raise ValueError('changed selection')
    atomic(path,json.dumps(result,indent=2))
    return result


def main(scenario):
    start()
    check_lock()
    if scenario not in ('transfer-tune','transfer-confirm') or pids():
        raise SystemExit('unknown or occupied')
    guard = Guard(min(1550,remaining()))
    if guard.stop() or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('coordination or GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    OUT.mkdir(exist_ok=True)
    if scenario=='transfer-tune':
        tasks = [(17,GRID)]
    else:
        info = freeze()
        if not info['confirm']:
            raise SystemExit('futility rule')
        tasks = [(seed,[info['rate']]) for seed in (29,41)]
    for seed,rates in tasks:
        meta,bundle = inputs(seed,'cuda')
        for rate in rates:
            if guard.stop():
                raise SystemExit('stopped')
            train('large','C',bundle,meta,guard,seed=seed,run=name(seed,rate),
                  peak=rate/10000,mode='transfer')
            check(seed,rate,meta)
        del bundle
        torch.cuda.empty_cache()
    atomic(OUT/(scenario+'.done'),json.dumps(tasks))


if __name__=='__main__':
    start()
    if sys.argv[1]=='select':
        print(int(freeze()['confirm']))
    else:
        main(sys.argv[1])
