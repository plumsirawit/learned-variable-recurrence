"""Independently compare E29b stored batches to E23 and the kernel stream."""
import json
import torch

from .control import start, blocked, atomic
from .data import sha
from .joint_fit import inputs, read
from .kernel_fit import OUT, DIGEST, SEEDS, MODES, K_SHA, INDEX
from .kernel_pool import OUT as K, load
from .disjoint import ACTIONS, BLOCKS


def audit(seed):
    start()
    path=OUT/f'{seed}.pt'
    old_meta,old=inputs(seed,'cpu')
    meta=read(path.with_suffix('.json'))
    if (old_meta['sha256']!=meta['original'] or sha(path.read_bytes())!=DIGEST[seed] or
            meta['sha256']!=DIGEST[seed] or sha((K/'pool.pt').read_bytes())!=K_SHA):
        raise ValueError('data drift')
    b=torch.load(path,weights_only=True,map_location='cpu')
    n=len(old['data'])
    if (not old['data'].equal(b['data'][:n]) or
        any(not old['panels'][k].equal(b['panels'][k]) for k in old['panels'])):
        raise ValueError('reference data changed')
    idx=load(K/'blocks.json',INDEX)
    ids=torch.load(K/'pool.pt',weights_only=True,map_location='cpu')
    ref=ids.unfold(0,513,512)[idx]
    x,y=b['data'][n:].unbind(1)
    if not x.equal(ref[:,:512]) or not y.equal(ref[:,1:]):
        raise ValueError('kernel reassembly')
    prior=old['draws']['broad']
    source=set(prior[:6400].flatten().tolist())
    first=set()
    counts=[]
    for mode in MODES:
        if blocked():
            raise SystemExit('paused')
        indices=b['draws'][mode]
        if indices.shape!=(9600,32) or not indices[6400:].equal(prior[6400:]):
            raise ValueError('supervision drift')
        prefix=indices[:6400]
        if (prefix.min()<ACTIONS or prefix.max()>=len(b['data']) or
            not (prefix.lt(ACTIONS+BLOCKS).sum(1)==4).all() or not (prefix.ge(n).sum(1)==16).all()):
            raise ValueError('batch mixture')
        selected=set(prefix.flatten().tolist())
        if not first<=selected or not {i for i in selected if i<n}<=source:
            raise ValueError('source membership')
        first=selected
        if mode=='expanded' and (selected-set(range(n,len(b['data'])))!=source or
            not prefix[:,:4].flatten().equal(prior[:3200,:8].flatten()) or
            not prefix[:,4:16].flatten().equal(prior[:3200,8:].flatten())):
            raise ValueError('different order')
        blocks=b['data'][sorted(selected),0].numpy()
        counts.append(len({v.tobytes() for v in blocks}))
        if counts[-1]!=len(selected):
            raise ValueError('duplicate inputs')
    if counts!=[95652,182264]:
        raise ValueError('distinct counts')
    report=dict(seed=seed,counts=counts,sha256=DIGEST[seed],tail_rows=102400)
    print(report)
    atomic(OUT/f'{seed}-audit.json',json.dumps(report))


if __name__=='__main__':
    for seed in SEEDS:
        audit(seed)
