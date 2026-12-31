"""E9 locked cached decoding. Recompute each interrupted batch with its original seed."""
import json
import os
import time
import torch

from .cached import Cache
from .chars import read
from .control import ROOT, atomic, start
from .data import sha
from .gpu_fit import Guard
from .mixed import check_lock, pids
from .scale_eval import load
from .scale_panel import OUT as PANEL
from .slate import NEURAL, OUT, support
from .train import SEP, PAD, END


@torch.inference_mode()
def decode(model,alphabet,goals,seed,stop,limit=128):
    device=model.embed.weight.device
    gen=torch.Generator(device=device).manual_seed(seed)
    prompts=[alphabet.encode(g)[-384:]+[SEP] for g in goals]
    width=max(map(len,prompts))
    x=torch.tensor([p+[PAD]*(width-len(p)) for p in prompts],device=device).repeat_interleave(8,0)
    lengths=torch.tensor(list(map(len,prompts)),device=device).repeat_interleave(8)
    cache=Cache(model)
    logits=cache.forward(x,lengths)
    generated=[]
    ended=torch.zeros(len(x),device=device,dtype=torch.bool)
    for i in range(limit):
        if i%8==0 and stop():
            raise SystemExit('decode interrupted')
        next_id=torch.multinomial(torch.softmax(logits/.8,-1),1,generator=gen)
        next_id[::8,0]=logits[::8].argmax(-1)
        generated.append(next_id[:,0])
        v=next_id[:,0]
        ended |= (v==END)|(v==PAD)|(v==SEP)
        if i==limit-1 or (i%8==7 and bool(ended.all())):
            break
        logits=cache.forward(next_id)
    raw=torch.stack(generated,1).tolist()
    results=[]
    for j,g in enumerate(goals):
        steps=[]
        for ids in raw[j*8:j*8+8]:
            text=''
            reason='length'
            n=len(ids)
            for pos,v in enumerate(ids):
                if v in (PAD,SEP,END):
                    n=pos+1
                    reason='special'
                    if v==END:
                        try:
                            text=alphabet.decode(ids[:pos])
                            reason='eos'
                        except UnicodeDecodeError:
                            reason='invalid_utf8'
                    break
            steps.append(dict(text=text,tokens=n,reason=reason))
        results.append(dict(goal_sha256=sha(g.encode()),steps=steps))
    return results,len(raw)*len(generated)


def validate_alphabet(run):
    meta=json.loads((ROOT/run/'summary.json').read_text())
    if 'alphabet' not in meta:
        # Adaptations save training statistics separately from their specification.
        state=torch.load(ROOT/run/'last.pt',map_location='cpu',weights_only=True)
        if state['stats']!=meta or state['spec'].get('objective')!='all_actions':
            raise ValueError('mismatched adaptation receipt')
        meta=state['spec']
    if meta['alphabet']!=sha((ROOT/'alphabet.json').read_bytes()):
        raise ValueError('alphabet drift')


def main(plans=None,budget=1550,*,support_fn=support,output=OUT,view=None):
    start()
    check_lock()
    if pids():
        raise SystemExit('existing workload')
    guard=Guard(budget)
    if torch.cuda.device_count()!=1:
        raise SystemExit('unexpected GPU count')
    torch.cuda.set_per_process_memory_fraction(.65)
    torch.set_float32_matmul_precision('highest')
    alphabet=read()
    rows,ids=support_fn()
    if plans is None:
        plans=[]
        for arm in NEURAL:
            family=arm.split('-')[0]
            report=json.loads((PANEL/f'{family}-calibration.json').read_text())
            run,=[s for s in report['selected'] if s.startswith(arm+'-')]
            plans.append((arm,run,20261220))
    for arm,run,base in plans:
        current=rows if view is None else view(arm,rows)
        if guard.stop():
            raise SystemExit('stopped')
        validate_alphabet(run)
        folder=output/arm
        folder.mkdir(exist_ok=True,parents=True)
        checkpoint=sha((ROOT/run/'last.pt').read_bytes())
        model=load(run).cuda()
        for off in range(0,len(ids),8):
            group=ids[off:off+8]
            goals=[current[i][0]['goal'] for i in group]
            seed=base+off
            dest=folder/f'batch-{off}.json'
            key=sha(json.dumps([arm,checkpoint,goals,seed]).encode())
            if dest.exists():
                existing=json.loads(dest.read_text())
                if existing['key']!=key or existing['ids']!=group:
                    raise ValueError('input drift')
                continue
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            begin=time.monotonic()
            cpu=time.process_time()
            outputs,positions=decode(model,alphabet,goals,seed,guard.stop)
            torch.cuda.synchronize()
            stats=dict(gen_s=time.monotonic()-begin,cpu_s=time.process_time()-cpu,
                       peak_bytes=torch.cuda.max_memory_allocated(),positions=positions)
            if guard.stop() or pids()-{str(os.getpid())}:
                raise SystemExit('stopped or contended')
            atomic(dest,json.dumps(dict(arm=arm,run=run,key=key,checkpoint=checkpoint,seed=seed,
                                        ids=group,outputs=outputs,**stats)))
            print(arm,off,stats,flush=True)
        del model
        torch.cuda.empty_cache()


if __name__=='__main__':
    main()
