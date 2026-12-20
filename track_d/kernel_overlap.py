"""Aligned 32-token and 512-token reuse in E29 versus E23. Exact byte comparisons."""
import json
import torch
from .control import start, atomic, blocked
from .data import sha
from .disjoint import BLOCKS, ACTIONS
from .joint_fit import inputs
from .kernel_pool import OUT, RICH, load


def spans(data):
    buf=data.contiguous().numpy().astype('<i2',copy=False)
    return {v.tobytes() for v in buf.reshape(-1,32)}


def main():
    start()
    m=load(OUT/'pool.json')
    if sha((OUT/'pool.pt').read_bytes())!=m['data_sha'] or m['alphabet']!=load(RICH/'summary.json')['alphabet']:
        raise ValueError('data drift')
    data=torch.load(OUT/'pool.pt',weights_only=True,map_location='cpu')
    keep=load(OUT/'blocks.json',m['index_sha'])
    rows=data.unfold(0,513,512)[keep,:512]
    unique=spans(rows)
    blocks={v.tobytes() for v in rows.numpy()}
    if len(blocks)!=len(keep):
        raise ValueError("duplicate")
    result=dict(positions=rows.numel(),distinct32=len(unique),distinct512=len(blocks),by_seed={})
    for seed in (29,41):
        if blocked():
            raise SystemExit('paused')
        meta,b=inputs(seed,'cpu')
        ix=b['draws']['broad'][:-3200].unique()
        pool=b['data'][ix,0]
        if len(pool)!=95652 or ix.min()<ACTIONS:
            raise ValueError('bad broad pool')
        ref=spans(pool)
        common=sum(v.tobytes() in blocks for v in pool.numpy())
        other=spans(b['data'][ACTIONS:ACTIONS+BLOCKS,0])
        result['by_seed'][seed]=dict(prior32=len(ref),overlap32=len(unique&ref),overlap512=common,
                                    union32=len(ref|unique),source32=len(other),source_overlap32=len(other&unique))
        del b,pool,ref,other
    print(result)
    atomic(OUT/'overlap.json',json.dumps(result,indent=2))


if __name__=='__main__':
    main()
