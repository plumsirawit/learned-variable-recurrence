"""One bounded ticket with a 3-rank NCCL group and independent rank-local models."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import json
import os
import sys
import time

import numpy as np
import torch
import torch.distributed as dist
import torch.multiprocessing as mp

from .guard import ROOT, check
from .train import FORMAL, compare, fit, shape, sha


def worker(rank, dest):
    dev = torch.device('cuda', rank)
    torch.cuda.set_device(dev)
    source = ROOT/'formal/actions.bin'
    if sha(source) != FORMAL:
        raise ValueError('wrong input')
    data = np.memmap(source, dtype='<u2', mode='r')
    dist.init_process_group('nccl', init_method=(dest/'nccl').as_uri(), rank=rank,
                            world_size=3, device_id=dev)
    def sync():
        dist.barrier(device_ids=[rank])
        torch.cuda.synchronize()
    def record(**row):
        with (dest/f'rank{rank}.jsonl').open('a') as f:
            print(json.dumps(row), file=f, flush=True)
    try:
        tensor = torch.zeros(46_346_752, device=dev)
        for _ in range(3):
            dist.all_reduce(tensor)
        sync()
        start = time.monotonic()
        for _ in range(20):
            dist.all_reduce(tensor)
        torch.cuda.synchronize()
        record(reduce_s=(time.monotonic()-start)/20, bytes=tensor.numel()*4)
        del tensor
        for length in (2048, 4096):
            for mode in ('single', 'independent', 'ddp'):
                sync()
                start = time.monotonic()
                result = None
                if mode != 'single' or rank == 0:
                    ddp = mode == 'ddp'
                    name = f'{mode}-{length}' + (f'-{rank}' if mode == 'independent' else '')
                    result = fit(dest/(name+'.pt'), data, shape(length), dev,
                                 seed=29 if ddp else 29+rank, steps=24,
                                 batch=8192//length, accum=3 if mode == 'single' else 1,
                                 rank=rank if ddp else 0, world=3 if ddp else 1)
                sync()
                if result:
                    record(**result, group_s=time.monotonic()-start)
                torch.cuda.empty_cache()
        sync()
        if rank == 0:
            opts = dict(seed=41, steps=6, batch=1, deterministic=True)
            def run(name, **kw):
                record(**fit(dest/(name+'.pt'), data, shape(2048), dev, **opts, **kw))
            run('reference')
            run('split', until=3)
            run('resume', resume=dest/'split.pt')
            compare(dest/'reference.pt', dest/'resume.pt')
            record(recovered=True)
        sync()
    finally:
        dist.destroy_process_group()



def restart_worker(rank, dest, part):
    dev = torch.device('cuda', rank)
    torch.cuda.set_device(dev)
    source = ROOT/'formal/actions.bin'
    if sha(source) != FORMAL:
        raise ValueError('wrong input')
    data = np.memmap(source, dtype='<u2', mode='r')
    dist.init_process_group('nccl', init_method=(dest/part).as_uri(), rank=rank,
                            world_size=3, device_id=dev)
    try:
        result = fit(dest/(part+'.pt'), data, shape(2048), dev, seed=41, steps=8, batch=2,
                     rank=rank, world=3, deterministic=True, until=4 if part == 'boundary' else 8,
                     resume=dest/'boundary.pt' if part == 'restarted' else None)
        if rank == 0:
            print(json.dumps(result), flush=True)
    finally:
        dist.destroy_process_group()


if __name__ == '__main__':
    check()
    if os.environ.get('D2_GUARD') != 'active':
        raise RuntimeError('launch via guard')
    dest = ROOT / ('ticket-' + str(time.time_ns()))
    dest.mkdir(mode=0o700)
    print(dest, flush=True)
    if sys.argv[1:] == ['final']:
        from .rehearse import run
        run(dest)
    elif sys.argv[1:] == ['recovery']:
        for part in ('control', 'boundary', 'restarted'):
            mp.spawn(restart_worker, args=(dest, part), nprocs=3)
        compare(dest/'control.pt', dest/'restarted.pt')
        print(json.dumps(dict(recovered=True)))
    elif not sys.argv[1:]:
        mp.spawn(worker, args=(dest,), nprocs=3)
    else:
        raise ValueError('unknown suite')
