"""E34 CPU scoring. Ranking inputs never include any outcomes."""
import json
import sys
import time
import torch

from . import joint_fit,pretrain
from .chars import read as alphabet
from .control import ROOT,atomic,start,blocked
from .data import sha
from .local_retrieval import panel,propose,read,digest
from .scale_eval import load,nll

OUT=ROOT/'prefix-ranking'
SEEDS=(29,41)
SIZES=('pilot','large')
MODES=('T','C','repeat')
PANELS=('main','additional')


def model_name(seed,size,mode):
    if seed not in SEEDS or size not in SIZES or mode not in MODES:
        raise ValueError('unsupported policy')
    if mode=='repeat':
        meta=read(joint_fit.OUT/f'{seed}.json')
        joint_fit.check(size,seed,mode,meta)
        return joint_fit.name(size,seed,mode)
    spec,=[s for s in pretrain.selected(seed,pretrain.selection()['chosen']) if tuple(s[:2])==(size,mode)]
    pretrain.check(spec)
    return pretrain.name(*spec)


def prepare(key,context="true"):
    if context not in ('true','shift','empty'):
        raise ValueError('unsupported context')
    rows=panel(key)
    info=[]
    cases=[]
    alpha=alphabet()
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('paused')
        acts=propose(r,p,i)[0]['recent']
        goal={'true':r['goal'],'empty':'','shift':rows[(i+257)%512][0]['goal']}[context]
        info.append(dict(site=digest(r,p),acts=acts,goal=goal))
        for j,t in enumerate(acts):
            if t and (v:=alpha.example(goal,t)):
                cases.append((i,j,v))
    return info,sorted(cases,key=lambda v:len(v[2][0]))


def score(key,info,cases,seed,size,mode):
    run=model_name(seed,size,mode)
    tag=f'{key}-{seed}-{size}-{mode}'
    checkpoint=sha((ROOT/run/'last.pt').read_bytes())
    key_sha=digest(tag,run,checkpoint,sha((ROOT/'alphabet.json').read_bytes()),info)
    path=OUT/(tag+'.json')
    if path.exists():
        if read(path)['key']!=key_sha:
            raise ValueError('policy changed')
        return
    model=load(run)
    t=time.monotonic()
    cpu=time.process_time()
    values=[[None]*8 for r in info]
    for off in range(0,len(cases),16):
        if blocked():
            raise SystemExit('stopped')
        batch=cases[off:off+16]
        losses,n=nll(model,[v for i,j,v in batch])
        if not torch.isfinite(losses).all() or n!=sum(sum(a!=-100 for a in v[1]) for i,j,v in batch):
            raise ValueError('invalid targets')
        for (i,j,v),loss in zip(batch,losses.tolist(),strict=True):
            values[i][j]=loss
    elapsed=time.monotonic()-t
    result=dict(key=key_sha,run=run,checkpoint=checkpoint,values=values,wall_s=elapsed,
                cpu_s=time.process_time()-cpu,threads=torch.get_num_threads())
    atomic(path,json.dumps(result))
    print(tag,len(cases),elapsed,result['cpu_s'],flush=True)


if __name__=='__main__':
    start()
    if torch.get_num_threads()!=3:
        raise ValueError('use three CPU threads')
    OUT.mkdir(exist_ok=True)
    for context in sys.argv[3:] or ['true']:
        for key in PANELS:
            info,cases=prepare(key,context)
            label=key if context=='true' else context+'-'+key
            for mode in MODES:
                score(label,info,cases,int(sys.argv[1]),sys.argv[2],mode)
