"""E28. Induce normal checkpoint stops on both sides of the optimizer reset."""
import json
import os
import sys
import torch

from .capacity import remaining
from .control import ROOT, start, atomic
from .data import sha
from .density_fit import inputs
from .gpu_fit import Guard
from .mixed import check_lock, pids
from .recipe_data import PHASE, audit
from .recipe_fit import train

DETERMINISTIC=os.environ.get('TRACK_D_DETERMINISTIC')=='1'
PREFIX='recoverydet' if DETERMINISTIC else 'recovery'
OUT=ROOT/PREFIX
REF=PREFIX+'-continuous'
RUN=PREFIX+'-interrupted'
N=240
BOUNDARY=96
CUTS=(0,49,157,N)


class Cut:
    def __init__(self,guard,at):
        self.guard=guard
        self.left=at
        self.planned=False

    @property
    def failed(self):
        return self.guard.failed

    def stop(self):
        if self.guard.stop():
            return True
        self.left-=1
        self.planned=self.left==0
        return self.planned


def source(device):
    meta,b=inputs(29,device)
    stream=b['draws']['C'].cpu()
    blocks=[stream[:BOUNDARY],stream[PHASE:PHASE+N-BOUNDARY]]
    ids=torch.cat(blocks)
    data=b['data'].cpu()
    meta['draws']={'C':[audit(data,x) for x in blocks]}
    meta['sha256']=sha(meta['sha256'].encode()+ids.numpy().tobytes())
    b['draws']={'C':ids.to(device)}
    return meta,b


def main(stage):
    start()
    check_lock()
    if stage not in (1,2,3) or pids() or remaining()<180:
        raise SystemExit('invalid or occupied')
    guard=Guard(min(125,remaining()))
    if guard.stop() or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('coordination or GPU')
    if DETERMINISTIC:
        if os.environ.get('CUBLAS_WORKSPACE_CONFIG')!=':4096:8':
            raise ValueError('missing cuBLAS workspace')
        torch.use_deterministic_algorithms(True)
    torch.cuda.set_per_process_memory_fraction(.65)
    OUT.mkdir(exist_ok=True)
    receipt=OUT/f'{stage}.json'
    if receipt.exists():
        raise ValueError('preserve receipts')
    path=ROOT/RUN/'last.pt'
    if stage>1:
        r=json.loads((OUT/f'{stage-1}.json').read_text())
        if r['step']!=CUTS[stage-1] or sha(path.read_bytes())!=r['sha256']:
            raise ValueError('restart drift')
    elif path.exists() or (ROOT/REF/'last.pt').exists():
        raise ValueError('existing checkpoints')
    meta,b=source('cuda')
    def fit(run,g):
        if guard.stop():
            raise SystemExit('paused')
        train('large','C',b,meta,g,seed=29,run=run,peak=.0003,schedule=(BOUNDARY,N))
    if stage==1:
        fit(REF,guard)
        torch.cuda.empty_cache()
    g=Cut(guard,CUTS[stage]-CUTS[stage-1]) if stage<3 else guard
    try:
        fit(RUN,g)
    except SystemExit:
        if stage==3 or not g.planned or guard.stop():
            raise
    stats=json.loads((ROOT/RUN/'summary.json').read_text())
    if stats['contended'] or stats['step']!=CUTS[stage] or guard.stop():
        raise SystemExit('incomplete or interrupted')
    atomic(receipt,json.dumps(dict(step=stats['step'],cpu=stats['cpu_s'],sha256=sha(path.read_bytes()))))


def compare(a,b,path='',details=None):
    if details is None:
        details=dict(tensors=0,elements=0,different=0,max_abs=0.)
    if type(a)!=type(b):
        raise ValueError(path)
    if isinstance(a,torch.Tensor):
        if a.shape!=b.shape or a.dtype!=b.dtype:
            raise ValueError(path)
        details['tensors']+=1
        details['elements']+=a.numel()
        if not torch.equal(a,b):
            details['different']+=1
            details['max_abs']=max(details['max_abs'],(a.double()-b.double()).abs().max().item())
    elif isinstance(a,(dict,list,tuple)):
        keys=list(a) if isinstance(a,dict) else range(len(a))
        if len(a)!=len(b):
            raise ValueError(path)
        for k in keys:
            compare(a[k],b[k],path+'/'+str(k),details)
    elif a!=b:
        raise ValueError(path)
    return details


def report():
    start()
    rec=json.loads((OUT/'3.json').read_text())
    if sha((ROOT/RUN/'last.pt').read_bytes())!=rec['sha256']:
        raise ValueError('final digest mismatch')
    def load(name):
        return torch.load(ROOT/name/'last.pt',weights_only=True,map_location='cpu')
    result={}
    for suffix in ('-stage1',''):
        a,b=[load(run+suffix) for run in (REF,RUN)]
        if a['spec']!=b['spec'] or a['spec']['steps']!=(BOUNDARY if suffix else N):
            raise ValueError('incompatible checkpoint')
        fields=['model'] if suffix else ['model','opt','rng','cuda_rng']
        metrics={k:compare(a[k],b[k]) for k in fields}
        for key in ('targets','nonpad','positions','step'):
            if a['stats'][key]!=b['stats'][key]:
                raise ValueError('exposure drift')
        metrics['cal']=[x['stats']['records'][-1]['cal'] for x in (a,b)]
        result[suffix or 'final']=metrics
    print(result)
    atomic(OUT/'comparison.json',json.dumps(result,indent=2))


if __name__=='__main__':
    if sys.argv[1]=='report':
        report()
    else:
        job,stage=sys.argv[1].split('-')
        if job!=PREFIX:
            raise ValueError('mode mismatch')
        main(int(stage))
