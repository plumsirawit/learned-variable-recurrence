"""E37. Restartable AdamW adaptation of the four frozen E20 C checkpoints."""
import json
import math
import sys
import time
from pathlib import Path
import torch
import torch.nn.functional as F

from .capacity import PARAMS,remaining
from .control import ROOT,start,atomic
from .data import sha
from .gpu_fit import Guard
from .joint_fit import peak
from .mixed import check_lock,pids
from .policy_data import OUT,POOL,STEPS,MODES,SEEDS,load,INV,V2
from .prefix_rank import model_name
from .recipe_fit import rate
from .scale_eval import load as student
from .width import set_rate


def parent(seed,size):
    name=model_name(seed,size,'C')
    key=name+'/last.pt'
    expected,=[s.split()[0] for s in Path('reports/track_d/artifacts.sha256').read_text().splitlines()
               if s.endswith('  '+key)]
    if sha((ROOT/key).read_bytes())!=expected:
        raise ValueError('parent identity')
    return name,expected


def validate():
    meta=load(OUT/'data.json')
    audit=load(POOL/'audit-16384.json')
    if (audit!=meta['audit'] or meta['inventory']!=INV or meta['manifest']!=V2 or
        audit['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()) or
        meta['counts']['sites']<400 or meta['counts']['files']<50 or
        meta['sha256']!=sha((OUT/'data.pt').read_bytes())):
        raise ValueError('data audit')
    return meta


def criterion(logits,y,pair):
    loss=F.cross_entropy(logits.transpose(1,2),y,reduction='none')
    labels=y.ne(-100).sum(1)
    mean=loss.sum(1)/labels
    action=loss[:24].sum()/labels[:24].sum()
    gap=mean[16:24]-mean[24:]
    rank=F.softplus(gap*5).mean()
    objective=action+.1*rank if pair else action
    return objective,torch.stack([action.detach(),rank.detach(),(gap<0).float().mean()])


def train(model,data,ids,spec,folder,guard,pause_at=0):
    folder.mkdir(exist_ok=True)
    cuda=data.is_cuda
    path=folder/'last.pt'
    model.train()
    opt=torch.optim.AdamW(model.parameters(),lr=spec['lr'],betas=(.9,.95),weight_decay=.1,fused=cuda)
    stats=dict(step=0,wall_s=0.,cpu_s=0.,peak_bytes=0,positions=0,targets=0,neg=0,
               contended=False,records=[],initial=spec['parent_sha'])
    if path.exists():
        ck=torch.load(path,weights_only=True,map_location='cpu')
        if ck['spec']!=spec or ck['stats']['contended']:
            raise ValueError('incompatible checkpoint')
        model.load_state_dict(ck['model'])
        opt.load_state_dict(ck['opt'])
        stats=ck['stats']
        torch.set_rng_state(ck['rng'])
        if cuda:
            torch.cuda.set_rng_state(ck['cuda_rng'])
        del ck
    steps=spec['steps']
    supervised=spec.get('objective')=='all_actions'
    if supervised and spec['arm'] not in ('G','L','masked','typed','uniform','same'):
        raise ValueError('not a context arm')
    active=32 if supervised else 24
    if ids.shape!=(steps,32) or steps<4 or stats['step']>steps:
        raise ValueError('schedule mismatch')
    if cuda:
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
    previous=stats['step']
    values=torch.zeros(7,dtype=torch.float64,device=data.device)
    t,c=time.monotonic(),time.process_time()
    for i in range(previous+1,steps+1):
        # Use the first segment of the standard cosine schedule for a single phase.
        lr=rate(i,steps,steps+2,spec['lr'])
        set_rate(opt,lr)
        x,y=data[ids[i-1]].long().unbind(1)
        opt.zero_grad(set_to_none=True)
        with torch.autocast(device_type=data.device.type,dtype=torch.bfloat16,enabled=cuda):
            logits=model(x)
        if supervised:
            total=F.cross_entropy(logits.float().transpose(1,2),y)
            metrics=torch.stack([total.detach(),total.new_zeros(()),total.new_zeros(())])
        else:
            total,metrics=criterion(logits.float(),y,spec['arm']=='P')
        del logits
        total.backward()
        norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        values[:3]+=metrics
        values[3:]+=torch.stack([norm,(norm>1).float(),y[:active].ne(-100).sum(),y[active:].ne(-100).sum()])
        halt=guard.stop() or i==pause_at
        if halt or i%128==0 or i==steps:
            seq=values.tolist()
            if not all(map(math.isfinite,seq)):
                raise ValueError('nonfinite objective')
            k=i-previous
            stats['targets']+=int(seq[5])
            stats['neg']+=int(seq[6])
            stats['positions']+=k*x.numel()
            stats['step']=i
            stats['contended']=guard.failed
            summary=dict(step=i,lr=lr,nll=seq[0]/k,diagnostic_rank=seq[1]/k,accuracy=seq[2]/k,
                         grad=seq[3]/k,clipped=seq[4]/k)
            if supervised:
                del summary['diagnostic_rank'],summary['accuracy']
            stats['records'].append(summary)
            if cuda:
                stats['peak_bytes']=max(stats['peak_bytes'],torch.cuda.max_memory_allocated())
            stats['wall_s']+=time.monotonic()-t
            stats['cpu_s']+=time.process_time()-c
            print(folder.name,summary,flush=True)
            tmp=folder/'last.tmp'
            torch.save(dict(spec=spec,stats=stats,model=model.state_dict(),opt=opt.state_dict(),
                       rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state() if cuda else None),tmp)
            tmp.replace(path)
            values.zero_()
            if halt:
                raise SystemExit('stopped with checkpoint')
            previous=i
            t,c=time.monotonic(),time.process_time()
    if guard.stop():
        raise SystemExit('stopped')
    atomic(folder/'summary.json',json.dumps(stats,indent=2))
    return stats


def key(size,seed,arm):
    if size not in PARAMS or arm not in MODES or seed not in SEEDS:
        raise ValueError('invalid arm')
    return f'policy-{size}-{seed}-{arm}'


def main(job):
    start()
    check_lock()
    _,size,token=job.split('-')
    seed=int(token)
    if (pids() or remaining()<1100 or size not in PARAMS or seed not in SEEDS or
        torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported()):
        raise SystemExit('resource or configuration')
    guard=Guard(min(remaining(),950))
    torch.cuda.set_per_process_memory_fraction(.65)
    meta=validate()
    bundle=torch.load(OUT/'data.pt',map_location='cpu',weights_only=True)
    data=bundle['data'].cuda()
    source,h=parent(seed,size)
    lr=peak(size)/10
    if not math.isclose(lr,{'pilot':1e-4,'large':3e-5}[size]):
        raise ValueError('parent rate')
    t,c=time.monotonic(),time.process_time()
    for arm in (MODES if seed==29 else MODES[::-1]):
        if guard.stop():
            raise SystemExit('stopped')
        ids=bundle['draws'][seed][arm]
        exposure=meta['exposure'][str(seed)][arm]
        if sha(ids.numpy().tobytes())!=exposure['schedule']:
            raise ValueError('schedule drift')
        torch.manual_seed(seed)
        model=student(source).cuda()
        cfg=torch.load(ROOT/source/'last.pt',map_location='cpu',weights_only=True)['spec']['config']
        spec=dict(config=cfg,params=PARAMS[size],seed=seed,steps=STEPS,batch=32,arm=arm,lr=lr,
                  parent=source,parent_sha=h,data_sha=meta['sha256'],alphabet=meta['audit']['alphabet'])
        if sum(p.numel() for p in model.parameters())!=spec['params']:
            raise ValueError('size')
        stats=train(model,data,ids.cuda(),spec,ROOT/key(size,seed,arm),guard)
        if (stats['positions']!=STEPS*32*512 or stats['targets']!=exposure['targets'] or
            stats['neg']!=exposure['neg'] or stats['contended']):
            raise ValueError('exposure mismatch')
        del model
    if guard.stop():
        raise SystemExit('paused')
    atomic(OUT/f'{job}.done',json.dumps(dict(data=meta['sha256'],parent=h,
           wall=time.monotonic()-t,cpu=time.process_time()-c)))


if __name__=='__main__':
    main(sys.argv[1])
