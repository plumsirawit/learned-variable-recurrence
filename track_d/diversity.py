"""E9. Exact same E7 curriculum on a larger train-only pool."""
from dataclasses import replace
import json
import torch

from .control import ROOT, start, blocked, atomic
from .chars import read
from .data import sha
from .expanded import OUT
from .formal import SIZES
from .gpu_fit import pack, fit


def population(path):
    alphabet=read()
    raw=(path/'pairs.json').read_bytes()
    if sha(raw)!=json.loads((path/'data_summary.json').read_text())['pairs_sha256']:
        raise ValueError('pool drift')
    result=[]
    for j,(goal,action) in enumerate(json.loads(raw)):
        if j%4096==0 and blocked():
            raise SystemExit('stopped')
        row=alphabet.example(goal,action)
        if row is not None:
            result.append(row)
    return result


def describe(path):
    pairs=population(path)
    gen=torch.Generator().manual_seed(20261211)
    ids=torch.randint(len(pairs),(12000,32),generator=gen)
    lengths=torch.tensor([len(x) for x,y in pairs])
    targets=torch.tensor([sum(t!=-100 for t in y) for x,y in pairs])
    counts=torch.bincount(ids.flatten(),minlength=len(pairs))
    stats=dict(eligible=len(pairs),unique_draws=int(counts.gt(0).sum()),draws=ids.numel(),
               epochs=ids.numel()/len(pairs),max_repetitions=int(counts.max()),
               distinct_pool_positions=int(lengths.sum()),pool_targets=int(targets.sum()),
               expected_nonpad=int(lengths[ids].sum()),expected_targets=int(targets[ids].sum()),
               expected_padded=int(lengths[ids].amax(1).sum())*32)
    print(path.name,stats)
    return stats


def train(mode,guard):
    from .mixed import check_lock
    check_lock()
    stats=json.loads((OUT/'exposure.json').read_text())['v2']
    data,lengths=pack(population(OUT))
    if len(lengths)!=stats['eligible']:
        raise ValueError('exposure drift')
    packed=data.cuda()
    cfg=replace(SIZES['pilot'],context=512,vocab=read().size)
    for lr in (3,10):
        if guard.stop():
            raise SystemExit('stopped')
        name=f'{mode}-{lr}'
        if lr==3 and not (ROOT/name/'last.pt').exists():
            fit(cfg,name,packed,lengths,guard,250,mode[-1],OUT)
        if guard.stop():
            raise SystemExit('stopped')
        fit(cfg,name,packed,lengths,guard,curriculum=mode[-1],dataset=OUT)
        if guard.stop():
            raise SystemExit('stopped')
        meta=json.loads((ROOT/name/'summary.json').read_text())
        for actual,expected in [('nonpad','expected_nonpad'),('targets','expected_targets'),
                                ('positions','expected_padded')]:
            if meta[actual]!=stats[expected]:
                raise ValueError('training budget mismatch')
        torch.cuda.empty_cache()


if __name__=='__main__':
    start()
    v1=describe(ROOT)
    v2=describe(OUT)
    atomic(OUT/'exposure.json',json.dumps(dict(v1=v1,v2=v2),indent=2))
