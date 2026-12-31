"""E51. Rerun the E29b schedule with only kernel block content changed."""
import sys
import torch
from .capacity import remaining,PARAMS
from .control import ROOT,start,atomic
from .data import sha
from .gpu_fit import Guard
from .joint_fit import peak,schedule,read
from .kernel_fit import DIGEST as PRIOR
from .mixed import check_lock,pids
from .obligation_plan import OUT,SEEDS,MODE,N
from .recipe_fit import train

DIGEST={29:'f3156e1b8650b5b6bb1b7fb188938a66b8465143cd06ec0e7ff7af8df4ba62fa',
        41:'3d8328c743f619c73caa4069ead40f1c9825916c548b7c9a41c32d8cf445abe2'}


def name(size,seed,mode):
    if size not in PARAMS or seed not in SEEDS or mode!=MODE:
        raise ValueError('wrong family')
    return f'obligation-{size}-{seed}'


def inputs(seed,device):
    p=OUT/f'{seed}.pt'
    m=read(p.with_suffix('.json'))
    if (m['seed']!=seed or m['prior']!=PRIOR[seed] or m['sha256']!=DIGEST[seed] or
        m['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()) or sha(p.read_bytes())!=DIGEST[seed] or
        read(OUT/f'{seed}-audit.json')!=dict(sha256=DIGEST[seed],slots=N)):
        raise ValueError('changed input')
    return m,torch.load(p,map_location=device,weights_only=True)


def check(size,seed,mode,meta):
    boundary,steps=schedule('broad')
    m=read(ROOT/name(size,seed,mode)/'summary.json')
    if (m['phase']!=boundary or m['step']!=steps or m['steps']!=steps or m['contended'] or
        m['params']!=PARAMS[size] or m['seed']!=seed or m['objective']!=MODE or
        m['data_sha256']!=DIGEST[seed] or meta['sha256']!=DIGEST[seed] or m['lr']!=peak(size) or
        m['positions']!=steps*16384 or m['targets']!=sum(d['targets'] for d in meta['draws'][MODE]) or
        m['records'][-1]['step']!=steps or 'width_mode' in m):
        raise ValueError('unmatched fit')
    return m


def main(job):
    start()
    check_lock()
    _,size,s=job.split('-')
    seed=int(s)
    if (job!=name(size,seed,MODE) or remaining()<1400 or pids() or torch.cuda.device_count()!=1
        or not torch.cuda.is_bf16_supported()):
        raise SystemExit('check budget, occupancy or hardware')
    guard=Guard(1250)
    torch.cuda.set_per_process_memory_fraction(.65)
    meta,b=inputs(seed,'cuda')
    if guard.stop():
        raise SystemExit('paused')
    train(size,MODE,b,meta,guard,seed=seed,run=job,peak=peak(size),schedule=schedule('broad'))
    check(size,seed,MODE,meta)
    atomic(OUT/(job+'.done'),DIGEST[seed])


if __name__=='__main__':
    main(sys.argv[1])
