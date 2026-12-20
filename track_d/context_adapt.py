"""E46. Adapt two independent seeds per width using matched labels and context slots."""
import json
import sys
import time
import torch
from .capacity import PARAMS,remaining
from .context_supply import OUT,SEEDS,STEPS,ARMS,INPUTS,load
from .control import ROOT,start,atomic
from .data import sha
from .gpu_fit import Guard
from .joint_fit import peak
from .mixed import check_lock,pids
from .policy_fit import train,parent
from .scale_eval import load as student
from .train import PAD

BIND='8176ce4c5e10adc791a24e3f16cc154ed981b23ce20970a7fa6787fb930d5c49'


def key(size,seed,arm):
    if size not in PARAMS or seed not in SEEDS or arm not in ARMS:
        raise ValueError('bad context variant')
    return f'contextgen-{size}-{seed}-{arm}'


def inputs(seed):
    meta=load(OUT/'data.json',BIND)
    if (meta['steps']!=STEPS or meta['source']!=INPUTS or meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())
        or meta['sha256']!=sha((OUT/'data.pt').read_bytes())):
        raise ValueError('data mismatch')
    bundle=torch.load(OUT/'data.pt',map_location='cpu',weights_only=True)
    ids=bundle['draws'][seed]
    v=meta['exposure'][str(seed)]
    if sha(ids.numpy().tobytes())!=v['schedule']:
        raise ValueError('schedule mismatch')
    for arm in ARMS:
        x,y=bundle['data'][arm].unbind(1)
        if (int(y.ne(-100).sum(1)[ids].sum())!=v['targets'] or
            int(x.ne(PAD).sum(1)[ids].sum())!=v['nonpad'][arm]):
            raise ValueError('exposure mismatch')
    return meta,bundle['data'],ids


def fit(job,*,arms=ARMS,data_fn=inputs,run_key=key,output=OUT,bind=BIND):
    start()
    check_lock()
    _,size,s=job.split('-')
    seed=int(s)
    if pids() or remaining()<550 or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('unavailable')
    guard=Guard(min(remaining(),480))
    torch.cuda.set_per_process_memory_fraction(.65)
    meta,data,ids=data_fn(seed)
    source,h=parent(seed,size)
    lr=peak(size)/10
    cfg=torch.load(ROOT/source/'last.pt',map_location='cpu',weights_only=True)['spec']['config']
    checks={}
    begin,cpu=time.monotonic(),time.process_time()
    for arm in (arms if seed==29 else arms[::-1]):
        if guard.stop():
            raise SystemExit('stopped')
        torch.manual_seed(seed)
        model=student(source).cuda()
        spec=dict(config=cfg,params=PARAMS[size],seed=seed,steps=STEPS,batch=32,arm=arm,lr=lr,
                  objective='all_actions',parent=source,parent_sha=h,data_sha=meta['sha256'],alphabet=meta['alphabet'])
        if sum(p.numel() for p in model.parameters())!=spec['params']:
            raise ValueError('parameters')
        folder=ROOT/run_key(size,seed,arm)
        rows=ids[arm] if isinstance(ids,dict) else ids
        stats=train(model,data[arm].cuda(),rows.cuda(),spec,folder,guard)
        if (stats['positions']!=STEPS*32*512 or stats['targets']!=meta['exposure'][s].get(arm,meta['exposure'][s])['targets']
            or stats['neg'] or stats['contended']):
            raise ValueError('non-matching fit')
        del model
        checks[arm]=sha((folder/'last.pt').read_bytes())
    if guard.stop():
        raise SystemExit('stopped')
    atomic(output/(job+'.done'),json.dumps(dict(parent=h,manifest=bind,checkpoints=checks,
           wall=time.monotonic()-begin,cpu=time.process_time()-cpu)))


if __name__=='__main__':
    if sys.argv[1]=='preflight':
        start()
        for seed in SEEDS:
            print(seed,inputs(seed)[0]['exposure'][str(seed)])
            for size in PARAMS:
                print(parent(seed,size),peak(size)/10)
    else:
        fit(sys.argv[1])
