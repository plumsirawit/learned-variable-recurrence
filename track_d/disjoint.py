"""E23 revised schedule. Remove all later supervised goal prompts from packed H."""
import json
import os
import sys
import torch
from .control import start, atomic, blocked, ROOT
from .data import sha
from .density_data import stream, packed
from .density_fit import inputs
from .joint_data import TAIL, LONG, SHORT, SEEDS, OUT as ORIGINAL
from .recipe_data import audit
from .train import SEP, PAD

OUT=ROOT/'disjoint'
ACTIONS=223421
BLOCKS=31884
UNIT=BLOCKS//4


def exclude(action,tail):
    # Compare the actual visible, truncated prompt rendered to the model.
    x=action[:,0]
    positions=x.eq(SEP)
    if not positions.sum(1).eq(1).all():
        raise ValueError('nonunique separator')
    ends=positions.to(torch.int16).argmax(1).tolist()
    arr=x.numpy().astype('<i2',copy=False)
    prompts=[sha(row[:n].tobytes()) for row,n in zip(arr,ends,strict=True)]
    held={prompts[j] for j in tail.unique().tolist()}
    valid=torch.tensor([j for j,p in enumerate(prompts) if p not in held])
    return valid,dict(supervised_prompts=len(held),eligible=len(valid),
                      eligible_prompts=len({prompts[i] for i in valid.tolist()}),
                      available=int((x[valid].ne(PAD).sum()+len(valid)).item()))


def draw(seed,pool,length,salt):
    return pool[stream(len(pool),length,torch.Generator().manual_seed(600000+seed+salt))]


def build(seed,inventory):
    start()
    meta,inputs_data=inputs(seed,'cpu')
    data=inputs_data['data']
    action=data[:ACTIONS]
    tail=inputs_data['draws']['T'][-TAIL:]
    valid,stats=exclude(action,tail)
    print(seed,stats,flush=True)
    if inventory:
        return
    if blocked() or stats['available']<=9*UNIT*512:
        raise SystemExit('short or paused')
    path=OUT/f'{seed}.pt'
    if path.exists():
        raise ValueError('preserve existing data')
    OUT.mkdir(exist_ok=True)
    source=data[ACTIONS+27358+26271:ACTIONS+27358+26271+BLOCKS]
    h,selected=packed(action[valid],9*UNIT,torch.Generator().manual_seed(700000+seed))
    h_rows=valid[selected]
    if torch.isin(h_rows,tail.unique()).any():
        raise ValueError('tail overlap')
    joined=torch.cat((action,source,h))
    c=draw(seed,torch.arange(BLOCKS)+ACTIONS,3*UNIT,100)
    g=draw(seed,torch.arange(9*UNIT)+ACTIONS+BLOCKS,9*UNIT,200)
    def mixed(groups,steps):
        n=steps-TAIL
        x=draw(seed,c[:groups*UNIT],n*8,300).view(n,8)
        y=draw(seed,g[:groups*3*UNIT],n*24,400).view(n,24)
        return torch.cat((torch.cat((x,y),1),tail))
    # Same C-only order as the prior audit.
    repeat=stream(BLOCKS,(SHORT-TAIL)*32,torch.Generator().manual_seed(200000+200+seed))
    ids=dict(repeat=torch.cat((repeat.view(-1,32)+ACTIONS,tail)),
             narrow=mixed(1,SHORT),broad=mixed(3,SHORT),long=mixed(3,LONG))
    if not ids['broad'][:-TAIL].equal(ids['long'][:SHORT-TAIL]):
        raise ValueError('prefix drift')
    old=json.loads((ORIGINAL/f'{seed}.json').read_text())
    draws={}
    for mode,x in ids.items():
        if blocked():
            raise SystemExit('paused')
        prefix=x[:-TAIL]
        a,b=audit(joined,prefix),audit(joined,x[-TAIL:])
        if (a['targets']!=prefix.numel()*512 or b!=meta['draws']['T'][1] or
            a['unique']!=BLOCKS*(3 if mode in ('broad','long') else 1) or
            prefix.min()<ACTIONS or not x[-TAIL:].equal(tail)):
            raise ValueError('invalid exposure')
        if mode=='repeat' and a['schedule']!=old['draws']['repeat'][0]['schedule']:
            raise ValueError('changed repeat')
        if mode!='repeat' and not (prefix.lt(ACTIONS+BLOCKS).sum(1)==8).all():
            raise ValueError('mixture drift')
        draws[mode]=[a,b]
    tmp=path.with_suffix('.tmp')
    torch.save(dict(data=joined,draws=ids,panels=inputs_data['panels'],h_rows=h_rows),tmp)
    os.replace(tmp,path)
    info=dict(seed=seed,source=meta['sha256'],alphabet=meta['alphabet'],sha256=sha(path.read_bytes()),
              prompts=stats,h_rows=len(h_rows),h_order=sha(h_rows.numpy().tobytes()),draws=draws)
    atomic(path.with_suffix('.json'),json.dumps(info,indent=2))
    print(seed,info['sha256'],info['h_rows'],[(k,x[0]['unique'],x[0]['targets']) for k,x in draws.items()])


if __name__=='__main__':
    for seed in SEEDS:
        build(seed,sys.argv[1:]==['inventory'])
