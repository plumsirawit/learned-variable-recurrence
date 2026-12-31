"""Concurrent independent CPU decoders with unchanged per-model math and batching."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

from .control import ROOT, start, blocked, atomic
from .data import sha
from .lean_workers import RESERVED, available
from .replicate import generate

GROUPS=('34-39','40-45','46-51','52-57','58-63','21-26')


def child(group,run,mode):
    start()
    import torch
    if (torch.get_num_threads()!=5 or os.environ.get('CUDA_VISIBLE_DEVICES')!='' or
        os.sched_getaffinity(0)!=set(range(int(group.split('-')[0]),int(group.split('-')[1])+1)) or
        os.sched_getaffinity(0)&RESERVED or available()<60):
        raise SystemExit('CPU allocation or available memory')
    if mode=='test':
        from .capacity_panel import roots
        from .capacity import OUT as reference
        rows=roots()
        folder=ROOT/'cpu-decoder-test'
        ids=list(range(32))
    elif mode=='kernel':
        from .joint_eval import support
        from .capacity import OUT as folder
        rows=support()
        ids=list(range(len(rows)))
    elif mode=='prospective':
        from .prospective import choose, OUT as folder
        rows=choose(quiet=True)
        ids=list(range(len(rows)))
    else:
        raise ValueError('unknown panel')
    folder.mkdir(exist_ok=True)
    predictions=generate(run,rows,ids,output=folder)
    if mode=='test':
        for i in (0,16):
            name=Path(f'decode-{run}')/f'{i}.json'
            a,b=[json.loads((d/name).read_text()) for d in (folder,reference)]
            if a['key']!=b['key'] or a['records']!=b['records']:
                raise ValueError('FP32 prediction drift')
    atomic(folder/(run+'.cpu.json'),json.dumps(dict(run=run,mode=mode,cores=group,
           hash=sha(json.dumps(predictions).encode()),threads=torch.get_num_threads())))


def launch(models,mode):
    if not 1<=len(models)<=len(GROUPS) or len(set(models))!=len(models) or blocked():
        raise ValueError('invalid CPU plans or paused')
    def one(item):
        group,run=item
        if blocked():
            raise SystemExit('paused')
        subprocess.run(['taskset','-c',group,sys.executable,'-u','-m','track_d.cpu_decode',group,run,mode],
                       check=True)
    with ThreadPoolExecutor(max_workers=len(models)) as pool:
        list(pool.map(one,zip(GROUPS,models)))


if __name__=='__main__':
    start()
    if sys.argv[1:]==['test']:
        launch(['pretrain-large-T-29-3','pretrain-large-C-29-3',
                'pretrain-pilot-T-29-6','density-29-C'],'test')
    else:
        child(*sys.argv[1:])
