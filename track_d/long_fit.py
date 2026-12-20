"""E53. A bounded paired training series on the audited longer exposure."""
import sys
import time
import torch
from .capacity import PARAMS,usage,remaining
from .control import ROOT,atomic,start,END
from .data import sha
from .exposure_plan import OUT,ARMS,SEEDS,ACTION,DENSE,load
from .gpu_fit import Guard
from .joint_fit import peak
from .long_audit import DIGEST
from .mixed import check_lock,pids
from .recipe_fit import train

SCHEDULE=(DENSE,DENSE+ACTION)
LIMITS={'pilot':1350,'large':2700}


def name(size,seed,mode):
    if size not in PARAMS or seed not in SEEDS or mode not in ARMS:
        raise ValueError('unknown arm')
    return f'longfit-{size}-{seed}-{mode}'


def inputs(seed,device):
    p=OUT/f'{seed}.pt'
    m=load(p.with_suffix('.json'))
    audit=load(OUT/f'{seed}-audit.json')
    if (m['seed']!=seed or m['sha256']!=DIGEST[seed] or m['sha256']!=audit['sha256']
        or sha(p.read_bytes())!=DIGEST[seed] or m['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())):
        raise ValueError('data or schedule drift')
    for j,arm in enumerate(ARMS):
        a,b=m['draws'][arm]
        if (a['unique']!=sum(v[j] for v in audit['coverage'].values()) or
            a['targets']!=DENSE*16384 or b['targets']!=audit['labels']):
            raise ValueError('exposure drift')
    return m,torch.load(p,map_location=device,weights_only=True)


def check(size,seed,mode,meta):
    m=load(ROOT/name(size,seed,mode)/'summary.json')
    boundary,n=SCHEDULE
    if (m['phase']!=boundary or m['step']!=n or m['steps']!=n or m['contended'] or
        m['params']!=PARAMS[size] or m['seed']!=seed or m['objective']!=mode or
        m['data_sha256']!=DIGEST[seed] or meta['sha256']!=DIGEST[seed] or m['lr']!=peak(size) or
        m['positions']!=n*16384 or m['targets']!=sum(d['targets'] for d in meta['draws'][mode]) or
        m['records'][-1]['step']!=n or 'width_mode' in m):
        raise ValueError('unmatched fit')
    return m


def budget(size):
    previous=sum(q['gpu_h']*3600+2 for q in usage() if q['name'].startswith('d1-medium-longfit-'))
    if min(remaining(),5*3600-previous,END-time.time()-300)<LIMITS[size]+120:
        raise SystemExit('insufficient budget or deadline margin')
    return LIMITS[size]


def main(job):
    start()
    check_lock()
    _,size,s,mode=job.split('-')
    seed=int(s)
    if (job!=name(size,seed,mode) or pids() or torch.cuda.device_count()!=1 or
        not torch.cuda.is_bf16_supported()):
        raise SystemExit('configuration, occupancy or hardware')
    guard=Guard(budget(size))
    torch.cuda.set_per_process_memory_fraction(.65)
    meta,b=inputs(seed,'cuda')
    if guard.stop():
        raise SystemExit('paused')
    train(size,mode,b,meta,guard,seed=seed,run=job,peak=peak(size),schedule=SCHEDULE)
    check(size,seed,mode,meta)
    atomic(OUT/(job+'.done'),DIGEST[seed])


if __name__=='__main__':
    main(sys.argv[1])
