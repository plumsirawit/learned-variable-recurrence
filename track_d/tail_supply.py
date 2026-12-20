"""E31b. Counterfactual prompt exclusions for longer action supervision. No fits."""
import json
import torch

from .control import start,blocked,atomic
from .definition_pool import audit,OUT,KERNEL,load
from .disjoint import ACTIONS,BLOCKS,SEEDS,exclude,packed
from .joint_fit import inputs
from .data import sha
from .recipe_data import PHASE,BATCH


def blocks(rows):
    return {r.tobytes() for r in rows.numpy()}


def estimate(seed,base):
    meta,b=inputs(seed,'cpu')
    x=b['data'][:ACTIONS]
    src=b['data'][ACTIONS:ACTIONS+BLOCKS,0]
    known=base|blocks(src)
    if len(known)!=len(base)+BLOCKS:
        raise ValueError('source repetition')
    gen=torch.Generator().manual_seed(20261220+seed)
    full=torch.randint(ACTIONS,(PHASE+12000,BATCH),generator=gen)[PHASE:]
    if not b['draws']['broad'][-3200:].equal(full[:3200]):
        raise ValueError('changed supervised prefix')
    lengths=x[:,1].ne(-100).sum(1)
    report={}
    for steps in (3200,6400,12000):
        if blocked():
            raise SystemExit('paused')
        tail=full[:steps]
        valid,info=exclude(x,tail)
        if steps==3200 and info!=meta['prompts']:
            raise ValueError('changed exclusions')
        stream,order=packed(x[valid],(info['available']-1)//512,torch.Generator().manual_seed(700000+seed))
        if torch.isin(valid[order],tail.unique()).any():
            raise ValueError('row collision')
        if steps==3200 and not stream[:71739].equal(b['data'][ACTIONS+BLOCKS:ACTIONS+BLOCKS+71739]):
            raise ValueError('packing drift')
        extra=blocks(stream[:,0])-known
        info.update(draws=tail.numel(),label_count=int(lengths[tail].sum()),rows=tail.unique().numel(),
                    packed=len(stream),new_blocks=len(extra),positions=(len(known)+len(extra))*512,
                    ids_sha=sha(tail.numpy().tobytes()),eligible_sha=sha(valid.numpy().tobytes()))
        report[steps]=info
        print(seed,steps,info,flush=True)
    return report


if __name__=='__main__':
    start()
    definitions=audit()
    m=load(KERNEL/'pool.json')
    if sha((KERNEL/'pool.pt').read_bytes())!=m['data_sha']:
        raise ValueError('kernel identity')
    k=torch.load(KERNEL/'pool.pt',weights_only=True,map_location='cpu')
    ids=load(KERNEL/'blocks.json',m['index_sha'])
    base=blocks(definitions.unfold(0,513,512)[:,:512])|blocks(k.unfold(0,513,512)[ids,:512])
    if len(base)!=6285+86612:
        raise ValueError('unexpected composition')
    report={seed:estimate(seed,base) for seed in SEEDS}
    atomic(OUT/'tails.json',json.dumps(report,indent=2))
