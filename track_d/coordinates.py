"""Short fixed-exposure coordinate check of width-aware AdamW groups, CPU only."""
from dataclasses import replace
import json
import torch
from .chars import read
from .control import ROOT, atomic, start, blocked
from .data import sha
from .formal import SIZES
from .gpu_fit import losses
from .model import Decoder
from .recipe_data import OUT
from .recipe_fit import rms, Monitor
from .width import configure, groups, set_rate

DEST = ROOT/'coordinates'


def probe(batches,seed,size,depth,mode):
    cfg = replace(SIZES[size],depth=depth,context=128,vocab=read().size)
    torch.manual_seed(seed)
    model = Decoder(cfg)
    ratios = configure(model,mode,initialize=True)
    optimizer = torch.optim.AdamW(groups(model,ratios),betas=(.9,.95))
    set_rate(optimizer,.0006)
    results = []
    for step,batch in enumerate(batches,1):
        if blocked():
            raise SystemExit('paused')
        x,y = batch.long().unbind(1)
        optimizer.zero_grad(set_to_none=True)
        monitor = Monitor(model,torch.ones_like(x,dtype=torch.bool))
        z = model(x)
        obj,_,_ = losses(z,x,y,False)
        obj.backward()
        monitor.before()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        optimizer.step()
        results.append(dict(step=step,grad=norm.item(),nll=obj.item(),logit_rms=rms(z).item(),
                            **monitor.after()))
    return results


def main():
    start()
    DEST.mkdir(exist_ok=True)
    path = OUT/'data.pt'
    if sha(path.read_bytes())!=json.loads((OUT/'data.json').read_text())['sha256']:
        raise ValueError('data drift')
    data = torch.load(path,weights_only=True,map_location='cpu')
    batches = data['data'][data['draws']['C'][:8,:8]][:,:,:,:128].contiguous()
    del data
    digest = sha(batches.numpy().tobytes())
    if batches[:, :,1].eq(-100).any():
        raise ValueError('sparse batch')
    records = []
    for seed in (17,29):
        for size,depth in (('pilot',9),('large',9),('large',12)):
            for mode in (['standard'] if size=='pilot' else ['standard','fan','transfer']):
                key = f'{size}-{depth}-{mode}-{seed}'
                dest = DEST/(key+'.json')
                if not dest.exists():
                    values = probe(batches,seed,size,depth,mode)
                    atomic(dest,json.dumps(dict(key=key,digest=digest,values=values)))
                rec = json.loads(dest.read_text())
                if rec['digest']!=digest or rec['key']!=key or len(rec['values'])!=8:
                    raise ValueError('changed probe')
                records.append(rec)
                print(key,round(rec['values'][-1]['nll'],4),flush=True)
    atomic(DEST/'results.json',json.dumps(records))


if __name__=='__main__':
    main()
