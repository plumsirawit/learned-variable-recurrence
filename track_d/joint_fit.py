"""E23. Only use audited disjoint inputs. Keep all rates frozen at the E20 selections."""
import json
import sys
import torch
from .capacity import remaining, PARAMS
from .control import ROOT, start, atomic
from .data import sha
from .disjoint import OUT, TAIL, SHORT, LONG, SEEDS
from .gpu_fit import Guard
from .mixed import check_lock, pids
from .pretrain import read, selection, OUT as TUNING
from .recipe_fit import train

GROUPS={'pilot':('repeat','narrow','broad'), 'large-pair':('narrow','broad'),
        'large-repeat':('repeat',), 'pilot-long':('long',)}


def schedule(mode):
    n=LONG if mode=='long' else SHORT
    return n-TAIL,n


def name(size,seed,mode):
    if size not in PARAMS or seed not in SEEDS or (mode=='long' and size!='pilot'):
        raise ValueError('unsupported')
    return f'joint-{size}-{seed}-{mode}'


def inputs(seed,device):
    if seed not in SEEDS:
        raise ValueError(seed)
    path=OUT/f'{seed}.pt'
    info=read(path.with_suffix('.json'))
    audit=read(OUT/f'{seed}-audit.json')
    if (info['seed']!=seed or sha(path.read_bytes())!=info['sha256'] or
        info['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()) or
        audit['prompt_collisions'] or audit['supervised_prompts']!=info['prompts']['supervised_prompts'] or
        audit['broad']['positions']!=48973824 or audit['narrow']['positions']!=16324608):
        raise ValueError('data or audit drift')
    return info,torch.load(path,map_location=device,weights_only=True)


def peak(size):
    control=read(TUNING/'selection.json')
    if selection()!=control:
        raise ValueError('selection drift')
    return control['chosen'][size+'-C']/10000


def check(size,seed,mode,meta):
    m=read(ROOT/name(size,seed,mode)/'summary.json')
    boundary,steps=schedule(mode)
    if (m['step']!=steps or m['phase']!=boundary or m['contended'] or
        m['seed']!=seed or m['params']!=PARAMS[size] or m['objective']!=mode or
        m['data_sha256']!=meta['sha256'] or m['lr']!=peak(size) or
        m['positions']!=steps*16384 or m['targets']!=sum(r['targets'] for r in meta['draws'][mode]) or
        m['records'][-1]['step']!=steps or 'width_mode' in m):
        raise ValueError('changed fit')
    return m


def main(scenario):
    start()
    check_lock()
    group,token=scenario.removeprefix('joint-').rsplit('-',1)
    seed=int(token)
    size=group.split('-')[0]
    if group not in GROUPS or seed not in SEEDS or pids():
        raise SystemExit('invalid or occupied')
    guard=Guard(min(remaining(),1630))
    if guard.stop() or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('coordination or GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    meta,data=inputs(seed,'cuda')
    for mode in GROUPS[group]:
        if guard.stop():
            raise SystemExit('interrupted')
        train(size,mode,data,meta,guard,seed=seed,run=name(size,seed,mode),peak=peak(size),
              schedule=schedule(mode))
        check(size,seed,mode,meta)
        torch.cuda.empty_cache()
    atomic(OUT/(scenario+'.done'),meta['sha256'])


if __name__=='__main__':
    main(sys.argv[1])
