"""E29b. Strictly bound data identities. Paired standard AdamW fitting."""
import json
import sys
import torch

from .capacity import remaining, PARAMS
from .control import ROOT, start, atomic
from .data import sha
from .gpu_fit import Guard
from .joint_fit import peak, schedule, read
from .kernel_plan import OUT, SEEDS, MODES, K_SHA, INDEX, SHORT, TAIL
from .mixed import check_lock, pids
from .recipe_fit import train

DIGEST={29:'8cda002a3a0fa647be0509db32a718d4cb5773c7339f84bce6dde46b62331eec',
        41:'616aa846094f1c8be6b2f268073b22311022d660fa1bb84a1fd9b1f1b8948647'}


def name(size,seed,mode):
    if size not in PARAMS or seed not in SEEDS or mode not in MODES:
        raise ValueError('bad plan')
    return f'kernel-{size}-{seed}-{mode}'


def inputs(seed,device):
    path=OUT/f'{seed}.pt'
    meta=read(path.with_suffix('.json'))
    proof=read(OUT/f'{seed}-audit.json')
    if (meta['seed']!=seed or meta['kernel']!=K_SHA or meta['index']!=INDEX or
        meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()) or meta['sha256']!=proof['sha256'] or
        proof['sha256']!=DIGEST[seed] or proof['counts']!=[95652,182264] or
        sha(path.read_bytes())!=DIGEST[seed]):
        raise ValueError('invalid audit or data')
    return meta,torch.load(path,weights_only=True,map_location=device)


def check(size,seed,mode,meta):
    m=read(ROOT/name(size,seed,mode)/'summary.json')
    if (m['step']!=SHORT or m['phase']!=SHORT-TAIL or m['contended'] or
        m['seed']!=seed or m['params']!=PARAMS[size] or m['objective']!=mode or
        m['data_sha256']!=meta['sha256'] or m['lr']!=peak(size) or
        m['positions']!=SHORT*16384 or m['targets']!=sum(r['targets'] for r in meta['draws'][mode]) or
        m['records'][-1]['step']!=SHORT or 'width_mode' in m):
        raise ValueError('changed fit')
    return m


def main(job):
    start()
    check_lock()
    _,size,value=job.split('-')
    seed=int(value)
    if size not in PARAMS or seed not in SEEDS or pids() or remaining()<1750:
        raise SystemExit('invalid request, GPU occupied or insufficient budget')
    guard=Guard(min(1630,remaining()))
    if guard.stop() or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('coordination or GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    meta,bundle=inputs(seed,'cuda')
    for mode in (MODES if seed==29 else MODES[::-1]):
        if guard.stop():
            raise SystemExit('stopped')
        train(size,mode,bundle,meta,guard,seed=seed,run=name(size,seed,mode),
              peak=peak(size),schedule=schedule(mode))
        check(size,seed,mode,meta)
        torch.cuda.empty_cache()
    atomic(OUT/(job+'.done'),meta['sha256'])


if __name__=='__main__':
    main(sys.argv[1])
