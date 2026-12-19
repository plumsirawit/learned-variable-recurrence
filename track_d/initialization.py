"""CPU coordinate diagnostic. Initial states only, no optimization or fit selection."""
from dataclasses import replace
import json
import math
import torch
from .chars import read
from .control import ROOT,atomic,start,blocked
from .data import sha
from .formal import SIZES
from .gpu_fit import losses
from .model import Decoder
from .recipe_data import OUT
from .recipe_fit import Monitor,rms
from .train import PAD


def measure(cfg,seed,batch,adjust):
    torch.manual_seed(seed)
    model=Decoder(cfg)
    if adjust:
        # Keep the observed pilot input variance of each hidden linear layer.
        # Head dimension and the tied embedding/readout retain reference behavior.
        with torch.no_grad():
            for layer in model.layers:
                for p in (layer.qkv,layer.proj,layer.gate):
                    p.weight.mul_(math.sqrt(320/cfg.width))
                layer.down.weight.mul_(math.sqrt(864/cfg.hidden))
    x,y=batch.long().unbind(1)
    monitor=Monitor(model,x.ne(PAD))
    logits=model(x)
    obj,_,_=losses(logits,x,y,False)
    obj.backward()
    monitor.before()
    norm=torch.nn.utils.get_total_norm([p.grad for p in model.parameters()],error_if_nonfinite=True)
    return dict(width=cfg.width,depth=cfg.depth,seed=seed,rescale=adjust,
                nll=obj.item(),grad=norm.item(),logit_rms=rms(logits[y.ne(-100)]).item(),
                params=sum(p.numel() for p in model.parameters()),
                values={k:v.item() for k,v in monitor.values.items()})


def main():
    start()
    raw=OUT/'data.pt'
    if sha(raw.read_bytes())!=json.loads((OUT/'data.json').read_text())['sha256']:
        raise ValueError('data drift')
    data=torch.load(raw,weights_only=True,map_location='cpu')
    batch=data['data'][data['draws']['T'][0]]
    result=[]
    for seed in (17,29,41):
        for size,depth,adjust in [('pilot',9,False),('large',9,False),('large',9,True),
                                  ('large',12,False),('large',12,True)]:
            if blocked():
                raise SystemExit('stopped')
            cfg=replace(SIZES[size],depth=depth,vocab=read().size,context=512)
            rec=measure(cfg,seed,batch,adjust)
            result.append(rec)
            print(seed,size,depth,adjust,round(rec['values'][f'{depth-1}.output'],5),flush=True)
    atomic(OUT/'initialization.json',json.dumps(result,indent=2))


if __name__=='__main__':
    main()
