"""E17 fixed-budget, paired curriculum schedules and calibration inputs."""
import json
import os
import torch
from .char_eval import calibration_rows
from .chars import read
from .control import ROOT,start,blocked,atomic
from .data import sha
from .diversity import population
from .expanded import OUT as V2
from .gpu_fit import pack
from .richer import OUT as RICH
from .train import PAD

OUT=ROOT/'recipes'
PHASE=1600
STEPS=4800
BATCH=32
SEED=17
ARMS=('T','B','C')


def fixed(data):
    if data.shape[2]>512:
        raise ValueError('long example')
    result=torch.full((data.size(0),2,512),PAD,dtype=torch.int16)
    result[:,1].fill_(-100)
    result[:,:,:data.size(2)]=data
    return result


def schedules(sizes):
    gen=torch.Generator().manual_seed(20261211)
    ids=torch.randint(sizes['action'],(STEPS,BATCH),generator=gen)
    s={'T':ids,'B':ids.clone(),'C':ids.clone()}
    offset=sizes['action']
    for col,k in [(16,'proof'),(24,'premise')]:
        s['B'][:PHASE,col:col+8]=offset+torch.randint(sizes[k],(PHASE,8),generator=gen)
        offset+=sizes[k]
    blocks=sizes['lang']
    stream=torch.cat([torch.randperm(blocks,generator=gen) for _ in range(1+(PHASE*BATCH-1)//blocks)])
    s['C'][:PHASE]=offset+stream[:PHASE*BATCH].reshape(PHASE,BATCH)
    return s


def audit(data,ids):
    lens=data[:,0].ne(PAD).sum(-1)
    targets=data[:,1].ne(-100).sum(-1)
    return dict(nonpad=int(lens[ids].sum()),targets=int(targets[ids].sum()),
                unique=ids.unique().numel(),schedule=sha(ids.numpy().tobytes()))


def prepare():
    start()
    OUT.mkdir(exist_ok=True)
    meta=json.loads((RICH/'summary.json').read_text())
    if (meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()) or
            meta['pools_sha']!=sha((RICH/'pools.pt').read_bytes())):
        raise ValueError('rich data mismatch')
    extra=torch.load(RICH/'pools.pt',weights_only=True,map_location='cpu')
    actions=population(V2)
    x=extra['lang'].unfold(0,513,512)
    pools=dict(action=fixed(pack(actions)[0]),proof=fixed(extra['proof']),
               premise=fixed(extra['premise']),lang=torch.stack([x[:,:-1],x[:,1:]],dim=1))
    sizes={k:len(v) for k,v in pools.items()}
    if list(sizes.values())!=[223421,27358,26271,31884]:
        raise ValueError('pool drift')
    data=torch.cat(list(pools.values()))
    del pools
    ids=schedules(sizes)
    # An identical random subset of rows actually drawn in the common last phase.
    uniq=ids['T'][PHASE:].unique()
    sample=uniq[torch.randperm(len(uniq),generator=torch.Generator().manual_seed(20261219))[:256]]
    panels=dict(train=data[sample],cal=fixed(pack(calibration_rows())[0]))
    if len(panels['cal'])!=362 or blocked():
        raise SystemExit('bad panel or stopped')
    draws={a:[audit(data,x[:PHASE]),audit(data,x[PHASE:])] for a,x in ids.items()}
    tmp=OUT/'data.tmp'
    torch.save(dict(data=data,draws=ids,panels=panels),tmp)
    os.replace(tmp,OUT/'data.pt')
    summary=dict(sizes=sizes,draws=draws,sha256=sha((OUT/'data.pt').read_bytes()),
                 v2=sha((V2/'pairs.json').read_bytes()),extra=meta['pools_sha'],alphabet=meta['alphabet'])
    atomic(OUT/'data.json',json.dumps(summary,indent=2))
    print(summary)


if __name__=='__main__':
    prepare()
