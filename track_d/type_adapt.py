"""E49. Use the E46 optimizer, parents, labels and replay schedule unchanged."""
import json
import sys
import torch
from .capacity import PARAMS
from .capacity_metrics import reference,score
from .chars import read as alphabet
from .context_adapt import fit,inputs as original,SEEDS
from .context_draws import PANELS,support
from .control import ROOT,start,atomic
from .data import sha
from .local_retrieval import panel
from .policy_fit import parent
from .restarts import digest
from .scale_eval import load as student
from .train import PAD
from .type_supply import TEXT,BASE,load,OUT,ARMS

BIND='1f2dcabef052e8790cb585546ba66c15d956e1f5c697097e114cd90d19a60dde'


def key(size,seed,arm):
    if size not in PARAMS or seed not in SEEDS or arm not in ARMS:
        raise ValueError('bad type family')
    return f'typetext-{size}-{seed}-{arm}'


def inputs(seed):
    meta=load(OUT/'data.json',BIND)
    if (meta['parent']!=BASE or meta['text']!=TEXT or meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())
        or meta['sha256']!=sha((OUT/'data.pt').read_bytes())):
        raise ValueError('data mismatch')
    data=torch.load(OUT/'data.pt',map_location='cpu',weights_only=True)
    ids=data['draws'][seed]
    v=meta['exposure'][str(seed)]
    if sha(ids.numpy().tobytes())!=v['schedule']:
        raise ValueError('schedule')
    for arm in ARMS:
        x,y=data['data'][arm].unbind(1)
        if int(y.ne(-100).sum(1)[ids].sum())!=v['targets'] or int(x.ne(PAD).sum(1)[ids].sum())!=v['nonpad']:
            raise ValueError('exposure')
    return meta,data['data'],ids


def checked(size,seed,arm):
    name=key(size,seed,arm)
    fit=load(OUT/f'typefit-{size}-{seed}.done')
    if (fit['manifest']!=BIND or fit['parent']!=parent(seed,size)[1] or
        fit['checkpoints'][arm]!=sha((ROOT/name/'last.pt').read_bytes())):
        raise ValueError('changed run')
    return name


def views():
    raw,_=support()
    text=load(OUT/'text.json',TEXT)
    for label in PANELS:
        for i,(item,info) in enumerate(zip(raw[label],text[label],strict=True)):
            if info['i']!=i:
                raise ValueError('order')
            for arm,ctx in zip(ARMS,info['ctx'],strict=True):
                item[arm]=ctx+item['goal']
            item['mode']=info['mode']
    return raw


def likelihood():
    a=alphabet()
    result={}
    for label,items in views().items():
        rows=panel(label)
        refs=reference(rows)
        xy={k:[] for k in ARMS}
        for (r,p),item,t in zip(rows,items,refs,strict=True):
            if digest(r,p)!=item['site']:
                raise ValueError('site')
            if item['mode']==0:
                continue
            for arm in ARMS:
                ex=a.example(item[arm],t)
                if ex:
                    xy[arm].append(ex)
        if [y for _,y in xy['typed']]!=[y for _,y in xy['masked']]:
            raise ValueError('unpaired labels')
        output=result[label]={}
        for seed in SEEDS:
            for size in PARAMS:
                for arm in ARMS:
                    name=checked(size,seed,arm)
                    model=student(name)
                    output[name]={k:score(model,xy[k]) for k in ARMS}
                    print(label,name,output[name],flush=True)
                    del model
    atomic(OUT/'likelihood.json',json.dumps(result,indent=2))


if __name__=='__main__':
    start()
    job=sys.argv[1]
    if job=='preflight':
        for seed in SEEDS:
            meta,data,ids=inputs(seed)
            if not torch.equal(ids,original(seed)[2]):
                raise ValueError('changed schedules')
            print(seed,meta['exposure'][str(seed)])
        print({k:len(v) for k,v in views().items()})
    elif job=='likelihood':
        likelihood()
    else:
        fit(job,arms=ARMS,data_fn=inputs,run_key=key,output=OUT,bind=BIND)
