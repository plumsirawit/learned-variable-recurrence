"""Width-aware controls, anchored at the 11.33M reference."""
import math
import torch


@torch.no_grad()
def configure(model,mode,*,initialize):
    if mode not in ('standard','fan','transfer'):
        raise ValueError(mode)
    if hasattr(model,'width_mode'):
        raise ValueError('duplicate configuration')
    model.width_mode = mode
    width = model.embed.embedding_dim
    hidden = model.layers[0].down.in_features
    ratios = {}
    for block in model.layers:
        if block.heads!=8 or width%8:
            raise ValueError('unexpected heads')
        if mode=='transfer' and width!=320:
            block.attention_scale = math.sqrt(40)/(width//8)
            model.logit_scale = 320/width
        for layer in (block.qkv,block.gate,block.proj,block.down):
            ratio = hidden/864 if layer is block.down else width/320
            if mode!='standard' and initialize and ratio!=1:
                layer.weight.mul_(1/math.sqrt(ratio))
            ratios[layer.weight] = ratio if mode=='transfer' else 1.
    return ratios


def groups(model,ratios,decay=.1):
    params = {}
    for p in model.parameters():
        factor = ratios.get(p,1.)
        params.setdefault(factor,[]).append(p)
    return [dict(params=ps,lr_scale=1/factor,weight_decay=decay*factor)
            for factor,ps in params.items()]


def set_rate(optimizer,lr):
    for g in optimizer.param_groups:
        g['lr'] = lr*g.get('lr_scale',1.)
