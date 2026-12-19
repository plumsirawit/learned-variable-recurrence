"""Single-process BF16 training under the shared lock. Host launch only via queue.sh fit."""
from dataclasses import asdict, replace
import json
import math
import os
import time

import torch
import torch.nn.functional as F
from .control import ROOT, COORD, atomic, blocked, start
from .data import sha
from .formal import inputs, SIZES
from .mixed import check_lock, pids
from .model import Decoder
from .train import PAD, SEP


def pack(rows):
    width = max(len(x) for x,y in rows)
    data = torch.full((len(rows),2,width),PAD,dtype=torch.int16)
    data[:,1].fill_(-100)
    lens = []
    for i,(x,y) in enumerate(rows):
        data[i,:,:len(x)] = torch.tensor([x,y],dtype=torch.int16)
        lens.append(len(x))
    return data,torch.tensor(lens)


class Guard:
    def __init__(self, limit):
        self.expiry = time.monotonic()+limit
        self.last = 0.
        self.failed = False

    def stop(self):
        now = time.monotonic()
        if now-self.last>5:
            self.last=now
            if pids()-{str(os.getpid())}:
                self.failed=True
        return self.failed or now>=self.expiry or blocked() or (COORD/'PAUSE_GPU').exists()


def losses(logits,x,y,joint):
    action = y.ne(-100)
    n = action.sum()
    if not joint:
        total = F.cross_entropy(logits.flatten(0,1),y.reshape(-1),reduction='sum')
        return total/n,total.detach(),n
    following = F.pad(x[:,1:],(0,1),value=PAD)
    goals = ~action & following.ne(SEP) & following.ne(PAD)
    targets = torch.where(goals,following,y)
    ce = F.cross_entropy(logits.flatten(0,1),targets.reshape(-1),reduction='none').reshape_as(y)
    total = (ce*action).sum()
    objective = total/n + .25*(ce*goals).sum()/goals.sum().clamp_min(1)
    return objective,total.detach(),n


def fit(cfg, name, packed, lengths, guard, pause=0, curriculum=None, dataset=ROOT, seed=17, continuation=None, updates=None):
    begin = time.monotonic()
    folder = ROOT/name
    folder.mkdir(exist_ok=True)
    path = folder/'last.pt'
    torch.manual_seed(seed)
    model = Decoder(cfg).cuda()
    opt = torch.optim.AdamW(model.parameters(),betas=(.9,.95),weight_decay=.1,fused=True)
    steps,batch,warm = (12000,32,600) if curriculum else (4000,16,200)
    if updates is not None:
        if continuation is not None or curriculum!='T' or updates not in (3556,12000,24000):
            raise ValueError('invalid scaling schedule')
        steps,warm=updates,round(updates*.05)
    if continuation is None:
        peak = int(name.rsplit('-',1)[1])*1e-4
    else:
        steps,batch,warm,peak=2000,32,100,.0001
    spec = dict(seed=seed,config=asdict(cfg),params=sum(p.numel() for p in model.parameters()),
                batch=batch,lr=peak,steps=steps,window=cfg.context-64,precision='bf16',
                data_sha256=json.loads((dataset/'data_summary.json').read_text())['pairs_sha256'])
    if curriculum:
        spec.update(objective=curriculum,window=384,alphabet=sha((ROOT/'alphabet.json').read_bytes()))
    stats = dict(step=0,wall_s=0.,cpu_s=0.,targets=0,nonpad=0,positions=0,attention_cells=0,
                 setup_s=0.,save_s=0.,peak_bytes=0,records=[],contended=False)
    draw_seed=20261211+seed-17
    if seed!=17:
        spec.update(draw_seed=draw_seed)
    if continuation is None:
        ids=torch.randint(len(lengths),(steps,batch),generator=torch.Generator().manual_seed(draw_seed))
    else:
        parent,ids,tag=continuation
        if ids.shape!=(steps,batch) or ids.min()<0 or ids.max()>=len(lengths):
            raise ValueError('continuation schedule')
        state=torch.load(parent,map_location='cpu',weights_only=True)
        if (state['spec']['config']!=spec['config'] or state['spec']['alphabet']!=spec['alphabet']
            or state['spec']['seed']!=seed or state['stats']['step']!=state['spec']['steps']
            or state['stats']['contended'] or state['spec']['objective']!='T'):
            raise ValueError('incompatible human parent')
        model.load_state_dict(state['model'])
        del state
        spec.update(parent=sha(parent.read_bytes()),schedule=sha(ids.numpy().tobytes()),
                    intervention=tag,draw_seed=20261219+seed)
    sizes=lengths[ids]
    widths=sizes.amax(1).tolist()
    actual=sizes.sum(1).tolist()
    ids=ids.cuda()
    if path.exists():
        state = torch.load(path,map_location='cpu',weights_only=True)
        if state['spec']!=spec:
            raise ValueError('incompatible state')
        model.load_state_dict(state['model'])
        opt.load_state_dict(state['opt'])
        torch.set_rng_state(state['rng'])
        torch.cuda.set_rng_state(state['cuda_rng'])
        stats = state['stats']
        del state
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    stats['setup_s']+=time.monotonic()-begin
    print(name,stats['step'],'setup',stats['setup_s'])
    total=torch.zeros((),device='cuda')
    count=torch.zeros((),device='cuda',dtype=torch.long)
    t0,cpu=time.monotonic(),time.process_time()
    for j in range(stats['step'],steps):
        i=j+1
        for g in opt.param_groups:
            g['lr']=peak*min(i/warm,.55+.45*math.cos(math.pi*max(0,i-warm)/(steps-warm)))
        width=widths[j]
        x,y = packed[ids[j],:,:width].long().unbind(1)
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda',dtype=torch.bfloat16):
            logits=model(x)
            obj,loss,n=losses(logits,x,y,curriculum=='J')
        obj.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        total+=loss.detach()
        count+=n
        stats['step']=i
        stats['positions']+=width*batch
        stats['attention_cells']+=width**2*batch
        stats['nonpad']+=actual[j]
        stop=guard.stop() or i==pause
        if stop or i%250==0 or i==steps or time.monotonic()-t0>=240:
            torch.cuda.synchronize()
            nll=float(total/count)
            if not math.isfinite(nll):
                raise ValueError('unstable training')
            stats['wall_s']+=time.monotonic()-t0
            stats['cpu_s']+=time.process_time()-cpu
            stats['targets']+=int(count)
            stats['peak_bytes']=max(stats['peak_bytes'],torch.cuda.max_memory_allocated())
            stats['contended'] |= guard.failed
            stats['records'].append(dict(step=i,train_nll=nll))
            print(name,i,nll,stats['nonpad']/stats['wall_s'],stats['peak_bytes'])
            total.zero_()
            count.zero_()
            save=time.monotonic()
            torch.save(dict(spec=spec,stats=stats,model=model.state_dict(),opt=opt.state_dict(),
                            rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state()), folder/'tmp.pt')
            os.replace(folder/'tmp.pt',path)
            stats['save_s']+=time.monotonic()-save
            atomic(folder/'summary.json',json.dumps(dict(stats,**spec),indent=2))
            t0,cpu=time.monotonic(),time.process_time()
            if stop:
                return


def main(mode="fit"):
    start()
    check_lock()
    if pids():
        raise SystemExit('occupied')
    guard=Guard(3200 if mode=="fit" else 4900)
    if torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('require one BF16 GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    if mode in ('wide-T','wide-J'):
        from .diversity import train
        train(mode,guard)
        return
    raw=(ROOT/'pairs.json').read_bytes()
    if sha(raw)!=json.loads((ROOT/'data_summary.json').read_text())['pairs_sha256']:
        raise ValueError('input mismatch')
    if mode in ('T','J'):
        from .chars import corpus, read
        alphabet,pairs = corpus()
        if read().symbols != alphabet.symbols:
            raise ValueError('alphabet drift')
        data,lengths = pack(pairs)
        cfg=replace(SIZES['pilot'],context=512,vocab=alphabet.size)
        packed=data.cuda()
        for lr in (3,10):
            if guard.stop():
                break
            name=f'char-{mode}-{lr}'
            if lr==3 and not (ROOT/name/'last.pt').exists():
                fit(cfg,name,packed,lengths,guard,250,mode)
            if not guard.stop():
                fit(cfg,name,packed,lengths,guard,curriculum=mode)
            torch.cuda.empty_cache()
        if guard.stop():
            raise SystemExit('guard stopped training')
        return
    if mode!='fit':
        raise ValueError(mode)
    for window in (192,704):
        if guard.stop():
            break
        begin=time.monotonic()
        data,lengths=pack(inputs(json.loads(raw),window))
        packed=data.cuda()
        print('packing',window,time.monotonic()-begin)
        cfg=replace(SIZES['pilot'],context=window+64)
        for lr in (3,10):
            if guard.stop():
                break
            name=f'context-{window}-{lr}'
            if window==192 and lr==3 and not (ROOT/name/'last.pt').exists():
                fit(cfg,name,packed,lengths,guard,250)
            if not guard.stop():
                fit(cfg,name,packed,lengths,guard)
            torch.cuda.empty_cache()
        del packed,data
    if guard.failed:
        raise SystemExit('contended')


if __name__=='__main__':
    import sys
    main(*sys.argv[1:])
