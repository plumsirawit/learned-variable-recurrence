"""E37. Label-blind scoring on the exact eight recent names, with FP32 parent checks."""
import json
import sys
import time
import torch
import torch.nn.functional as F

from .capacity import remaining
from .chars import read as alphabet
from .control import start,atomic,ROOT,blocked
from .data import sha
from .formal import batchify
from .gpu_fit import Guard
from .local_retrieval import propose
from .mixed import check_lock,pids
from .policy_data import OUT,load,MODES
from .policy_fit import key,parent
from .policy_panel import prepare as fresh
from .prefix_rank import prepare,OUT as OLD
from .restarts import digest
from .scale_eval import load as student

PANELS=('new','main','additional')


def examples(panel):
    if panel in ('main','additional'):
        return prepare(panel)
    if panel!='new':
        raise ValueError('unknown panel')
    rows,sites=fresh()
    alpha=alphabet()
    items=[]
    cases=[]
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('paused')
        acts=propose(r,p,i)[0]['recent']
        items.append(dict(site=sites[i],acts=acts,goal=r['goal']))
        for j,t in enumerate(acts):
            if t and (v:=alpha.example(r['goal'],t)):
                cases.append((i,j,v))
    return items,sorted(cases,key=lambda x:len(x[2][0]))


def build():
    start()
    OUT.mkdir(exist_ok=True)
    inputs={}
    for panel in PANELS:
        info,cases=examples(panel)
        inputs[panel]=dict(info=info,signature=digest(info),cases=cases)
        print(panel,len(cases),digest(info),flush=True)
    path=OUT/'slates.json'
    text=json.dumps(inputs)
    if path.exists() and path.read_text()!=text:
        raise ValueError('changed input')
    atomic(path,text)
    print(sha(text.encode()))


def schedule(cases,batch,device):
    result=[]
    for off in range(0,len(cases),batch):
        block=cases[off:off+batch]
        x,y=batchify([v for _,_,v in block])
        result.append(([(i,j) for i,j,_ in block],x.to(device),y.to(device)))
    return result


@torch.inference_mode()
def score(model,inputs,n,guard):
    values=[[None]*8 for _ in range(n)]
    cuda=inputs[0][1].is_cuda
    if cuda:
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
    begin,c=time.monotonic(),time.process_time()
    positions=0
    outputs=[]
    for ids,x,y in inputs:
        if guard.stop():
            raise SystemExit('paused')
        pred=model(x)
        loss=F.cross_entropy(pred.transpose(1,2),y,reduction='none').sum(1)
        outputs.append((ids,loss))
        positions+=x.numel()
    if cuda:
        torch.cuda.synchronize()
    wall,cpu=time.monotonic()-begin,time.process_time()-c
    for ids,loss in outputs:
        if not torch.isfinite(loss).all():
            raise ValueError('nonfinite score')
        for (i,j),v in zip(ids,loss.tolist(),strict=True):
            if values[i][j] is not None:
                raise ValueError('duplicate')
            values[i][j]=v
    return dict(values=values,positions=positions,wall_s=wall,cpu_s=cpu,
                peak=torch.cuda.max_memory_allocated() if cuda else 0)


def order(items,values):
    alpha=alphabet()
    ordered=[]
    for row,v in zip(items,values,strict=True):
        lengths=[len(alpha.encode(t))+1 if t else 0 for t in row['acts']]
        if len(v)!=8 or any((z is not None)!=(0<n<=128) for z,n in zip(v,lengths,strict=True)):
            raise ValueError('score layout')
        ordered.append(sorted(range(8),key=lambda j:(not lengths[j],
            v[j]/lengths[j] if v[j] is not None else float('inf'))))
    return ordered


def drift(seed,size,panel,info,results,checkpoint):
    name=f'{panel}-{seed}-{size}-C'
    earlier=load(OLD/(name+'.json'))
    if earlier['checkpoint']!=checkpoint:
        raise ValueError('CPU reference identity')
    a,b=earlier['values'],results['values']
    delta=[abs(x-y) for u,v in zip(a,b,strict=True) for x,y in zip(u,v,strict=True) if x is not None]
    x,y=order(info,a),order(info,b)
    return dict(max_loss=max(delta),first=sum(s[0]!=t[0] for s,t in zip(x,y)),order=sum(s!=t for s,t in zip(x,y)))


def main(job):
    start()
    check_lock()
    _,size,seed=job.split('-')
    seed=int(seed)
    if pids() or remaining()<1100 or torch.cuda.device_count()!=1:
        raise SystemExit('resource guard')
    guard=Guard(min(950,remaining()))
    torch.cuda.set_per_process_memory_fraction(.65)
    torch.set_float32_matmul_precision('highest')
    source,h=parent(seed,size)
    proof=load(OUT/f'policy-{size}-{seed}.done')
    data=load(OUT/'data.json')
    if proof['parent']!=h or proof['data']!=data['sha256']:
        raise ValueError('fit receipt')
    slates=load(OUT/'slates.json',SLATE_SHA)
    inputs={p:schedule(slates[p]['cases'],32,'cuda') for p in PANELS}
    checks={}
    for arm in ('base',*MODES):
        if guard.stop():
            raise SystemExit('stopped')
        run=source if arm=='base' else key(size,seed,arm)
        checkpoint=sha((ROOT/run/'last.pt').read_bytes())
        path=OUT/f'scores-{size}-{seed}-{arm}.json'
        tag=digest(run,arm,h,checkpoint,SLATE_SHA,data['sha256'])
        if path.exists():
            rec=load(path)
            if rec['tag']!=tag:
                raise ValueError('input drift')
        else:
            model=student(run).cuda()
            rec=dict(tag=tag,run=run,arm=arm,checkpoint=checkpoint,panels={},drift={})
            if arm!='base':
                spec=torch.load(ROOT/run/'last.pt',map_location='cpu',weights_only=True)['spec']
                if spec['arm']!=arm or spec['parent_sha']!=h or spec['data_sha']!=data['sha256']:
                    raise ValueError('training identity drift')
            for p in PANELS:
                info=slates[p]['info']
                v=score(model,inputs[p],len(info),guard)
                order(info,v['values'])
                if arm=='base' and p!='new':
                    drift_rec=drift(seed,size,p,info,v,checkpoint)
                    if drift_rec['max_loss']>.05 or drift_rec['first']>1:
                        raise ValueError(('CPU/GPU drift',drift_rec))
                    rec['drift'][p]=drift_rec
                rec['panels'][p]=v
            del model
            if guard.stop():
                raise SystemExit('paused')
            atomic(path,json.dumps(rec))
        checks[arm]=sha(path.read_bytes())
        print(run,rec['drift'],[(k,round(z['wall_s'],3)) for k,z in rec['panels'].items()],flush=True)
    if guard.stop():
        raise SystemExit('paused')
    atomic(OUT/(job+'.done'),json.dumps(checks))


SLATE_SHA='1f58e152cb019b0702f21e46f1ce35e0583712d656e3e580b6399db042989e5d'
if __name__=='__main__':
    if sys.argv[1:] == ['build']:
        build()
    else:
        main(sys.argv[1])
