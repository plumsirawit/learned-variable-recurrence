"""E59b. Transfer the same broad E53 checkpoints with a smaller action peak."""
import sys
import time
import torch

from . import long_fit as ref
from .capacity import PARAMS,usage,remaining
from .control import ROOT,start,atomic,END
from .dense_boundary import boundary
from .gpu_fit import Guard
from .joint_fit import peak
from .long_fit import inputs,SCHEDULE,DIGEST,load
from .mixed import check_lock,pids
from .recipe_fit import train

OUT=ROOT/'transfer-peak'
ARMS=('broad',)
LIMIT=dict(pilot=650,large=1200)


def name(size,seed,mode):
    ref.name(size,seed,mode)
    if mode not in ARMS:
        raise ValueError('wrong dense pool')
    return f'tailfit-{size}-{seed}'


def source(size,seed,meta):
    mode='broad'
    prev=ref.name(size,seed,mode)
    h=load(ref.OUT/f'densecheck-{size}-{seed}.json')['hashes'][mode]
    if boundary(size,seed,mode,meta)!=h:
        raise ValueError('checkpoint identity drift')
    return ROOT/(prev+'-stage1')/'last.pt',h,peak(size)


def check(size,seed,mode,meta):
    base=ref.check(size,seed,mode,meta)
    m=load(ROOT/name(size,seed,mode)/'summary.json')
    old=m['inherited']
    if (m['contended'] or m['lr']!=peak(size)/4 or m['dense_peak']!=base['lr'] or
        m['dense_parent']!=source(size,seed,meta)[1] or
        any(m[k]!=base[k] for k in ('phase','steps','step','params','seed','objective','data_sha256',
                                    'positions','nonpad','targets','alphabet','precision','batch','config')) or
        any([r for r in m[k] if r['step']<=m['phase']]!=[r for r in base[k] if r['step']<=m['phase']]
            for k in ('records','probes')) or old['targets']!=m['phase']*16384 or
        m['targets']-old['targets']!=meta['draws'][mode][1]['targets'] or
        m['positions']-old['positions']!=12000*16384 or
        any(m[k]<=old[k] for k in ('wall_s','cpu_s')) or m['records'][-1]['step']!=m['step']):
        raise ValueError('action transfer mismatch')
    return m


def main(job):
    start()
    check_lock()
    _,size,s=job.split('-')
    seed=int(s)
    if (name(size,seed,'broad')!=job or pids() or torch.cuda.device_count()!=1
            or not torch.cuda.is_bf16_supported()):
        raise SystemExit('wrong job, hardware or occupancy')
    used=sum(3600*t['gpu_h']+2 for t in usage() if t['name'].startswith('d1-medium-tailfit-'))
    if min(5400-used,remaining(),END-time.time()-300)<LIMIT[size]+120:
        raise SystemExit('time limit')
    guard=Guard(LIMIT[size])
    torch.cuda.set_per_process_memory_fraction(.65)
    OUT.mkdir(exist_ok=True)
    meta,b=inputs(seed,'cuda')
    src=source(size,seed,meta)
    if guard.stop():
        raise SystemExit('stopped')
    train(size,'broad',b,meta,guard,seed=seed,run=job,peak=peak(size)/4,schedule=SCHEDULE,branch=src)
    check(size,seed,'broad',meta)
    atomic(OUT/(job+'.done'),src[1])


if __name__=='__main__':
    main(sys.argv[1])
