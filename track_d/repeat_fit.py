"""Second paired E7 replicate at the frozen selected learning rate."""
from dataclasses import replace
import json
import torch

from .chars import corpus,read
from .control import ROOT,start
from .formal import SIZES
from .gpu_fit import fit,pack,Guard
from .mixed import check_lock,pids


def run():
    start()
    check_lock()
    if pids():
        raise SystemExit('occupied')
    guard=Guard(1500)
    if torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('require one BF16 GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    alphabet,rows=corpus()
    if alphabet.symbols!=read().symbols or len(rows)!=88243:
        raise ValueError('population changed')
    data,lengths=pack(rows)
    cfg=replace(SIZES['pilot'],context=512,vocab=alphabet.size)
    packed=data.cuda()
    for arm in ('T','J'):
        if guard.stop():
            raise SystemExit('stopped')
        name=f'seed29-{arm}-10'
        fit(cfg,name,packed,lengths,guard,curriculum=arm,seed=29)
        if guard.stop():
            raise SystemExit('stopped')
        meta=json.loads((ROOT/name/'summary.json').read_text())
        if meta['step']!=12000 or meta['draw_seed']!=20261223 or meta['contended']:
            raise RuntimeError('incomplete fit')
        torch.cuda.empty_cache()


if __name__=='__main__':
    run()
