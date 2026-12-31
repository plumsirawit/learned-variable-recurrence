"""E58. Matched-prompt human and uniform human E46 continuation controls."""
import json
import sys
import time
import torch

from .capacity import remaining,usage,PARAMS
from .context_adapt import fit
from .context_draws import support,DRAWS,PANELS
from .control import ROOT,start,END,atomic
from .data import sha
from .decode import main as decode
from .label_control import OUT,ARMS,SEEDS,COUNT,OLD,schedules,original,exposure,load
from .policy_fit import parent

BIND='f901a47a6ef631c2d4c9e505c9ab843fda0ae49eb7f0ed6f65cfaa571332ce14'


def inputs(seed):
    plan=load(OUT/'plan.json',BIND)
    m,b,ids=original(seed)
    if plan['verified']!=OLD:
        raise ValueError('verification drift')
    d=schedules(seed,ids,torch.tensor(plan['same_rows']))
    x=b['L']
    for arm,rows in dict(d,verified=ids).items():
        obs=exposure(x,rows)
        targets=plan['seeds'][str(seed)][arm]
        if any(targets[k]!=v for k,v in obs.items()) or not torch.equal(rows[:,:28],ids[:,:28]):
            raise ValueError('incorrect exposure')
    meta=dict(sha256=BIND,alphabet=m['alphabet'],exposure=plan['seeds'])
    return meta,{arm:x[:COUNT] for arm in ARMS},d


def key(size,seed,arm):
    if size not in PARAMS or seed not in SEEDS or arm not in ARMS:
        raise ValueError('unsupported policy')
    return f'labelpolicy-{size}-{seed}-{arm}'


def tag(label,size,seed,arm,j):
    if label not in PANELS or j!=0:
        raise ValueError('unsupported draw')
    return label+'-'+key(size,seed,arm)


def plans(size,seed):
    receipt=load(OUT/f'labelfit-{size}-{seed}.done')
    if receipt['manifest']!=BIND or receipt['parent']!=parent(seed,size)[1]:
        raise ValueError('parent drift')
    batch=[]
    for arm in ARMS:
        name=key(size,seed,arm)
        if receipt['checkpoints'][arm]!=sha((ROOT/name/'last.pt').read_bytes()):
            raise ValueError('bad weights')
        batch.extend((tag(label,size,seed,arm,0),name,DRAWS[0]) for label in PANELS)
    return batch


def view(name,data):
    label,_,size,s,arm=name.split('-')
    if name!=tag(label,size,int(s),arm,0):
        raise ValueError('incorrect plan')
    return {str(i):({'goal':v['context']+v['goal']},'') for i,v in enumerate(data[label])}


def main(job):
    start()
    if job=='preflight':
        from .context_draws import view as prior,tag as oldtag
        data,_=support()
        for seed in SEEDS:
            inputs(seed)
            for size in PARAMS:
                print(size,seed,parent(seed,size)[0])
                for label in PANELS:
                    for arm in ARMS:
                        if view(tag(label,size,seed,arm,0),data)!=prior(oldtag(label,size,seed,'L',0),data):
                            raise ValueError('changed prompt')
        return
    used=sum(t['gpu_h']*3600+2 for t in usage() if t['name'].startswith('d1-medium-label'))
    if min(3600-used,remaining(),END-time.time()-300)<550:
        raise SystemExit('budget or deadline')
    op,size,s=job.split('-')
    if op=='labelfit':
        fit(job,arms=ARMS,data_fn=inputs,run_key=key,output=OUT,bind=BIND)
    elif op=='labeldraw':
        batch=plans(size,int(s))
        decode(batch,budget=480,support_fn=support,output=OUT,view=view)
        atomic(OUT/(job+'.done'),json.dumps(batch))
    else:
        raise ValueError(op)


if __name__=='__main__':
    main(sys.argv[1])
