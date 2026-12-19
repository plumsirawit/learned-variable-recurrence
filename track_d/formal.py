"""Teacher-free Mathlib tactic imitation using the Track D dense reference."""
import argparse
from dataclasses import asdict
import fcntl
import json
import math
import os
import time

import torch
import torch.nn.functional as F

from .control import ROOT, start, blocked, atomic
from .data import sha
from .model import Config, Decoder
from .train import PAD, SEP, END

SIZES = {'small': Config(), 'pilot': Config(width=320, heads=8, depth=9, hidden=864),
         'large': Config(width=512, heads=8, depth=12, hidden=1376)}


def inputs(rows, window):
    result = []
    for s,t in rows:
        a = list(t.encode())
        if len(a) <= 63:
            context = list(s.encode()[-window:])+[SEP]
            result.append((context+a, [-100]*(len(context)-1)+a+[END]))
    return result


def batchify(rows):
    size = max(len(x) for x,y in rows)
    x = torch.tensor([x+[PAD]*(size-len(x)) for x,y in rows])
    y = torch.tensor([y+[-100]*(size-len(y)) for x,y in rows])
    return x, y


def objective(logits, labels, denom, batch, weighting):
    losses = F.cross_entropy(logits.transpose(1,2), labels, reduction='none')
    if weighting == 'action':
        n = labels.ne(-100).sum(1)
        return (losses.sum(1)/n).sum()/batch, losses.detach().sum()
    return losses.sum()/denom, losses.detach().sum()


def run(name, size, seed, steps, batch, lr, window, accum, weighting, arm=None):
    start()
    c = SIZES[size]
    if window < 1 or window+64 > c.context or steps < 1 or batch%accum:
        raise ValueError('invalid budget')
    run_dir = ROOT / name
    if run_dir.parent != ROOT or name in ('.','..'):
        raise ValueError(name)
    run_dir.mkdir(exist_ok=True)
    lock = (run_dir/'run.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
    path = run_dir/'last.pt'
    raw = (ROOT/'pairs.json').read_bytes()
    digest = sha(raw)
    if digest != json.loads((ROOT/'data_summary.json').read_text())['pairs_sha256']:
        raise ValueError('data changed')
    rows = inputs(json.loads(raw), window)
    torch.manual_seed(seed)
    model = Decoder(c)
    params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), betas=(.9,.95), weight_decay=.1)
    rng = torch.Generator().manual_seed(20261211)
    spec = dict(seed=seed, steps=steps, batch=batch, lr=lr, window=window, accum=accum,
                config=asdict(c), params=params, eligible=len(rows), data_sha256=digest)
    if weighting != 'byte':
        spec['weighting'] = weighting
    if arm:
        from .demos import PARENT, build
        if (steps,batch,lr,window,weighting,size)!=(500,16,.0001,192,'byte','small'):
            raise ValueError('E3 protocol mismatch')
        parent = torch.load(ROOT/PARENT/'last.pt',weights_only=True)
        if parent['stats']['step']!=4000 or parent['spec']['data_sha256']!=digest:
            raise ValueError('wrong parent')
        model.load_state_dict(parent['model'])
        additions, extra = build(arm,seed,json.loads(raw),inputs)
        spec.update(extra)
        rng.manual_seed(20261219+seed)
    stats = dict(step=0, wall_s=0., cpu_s=0., targets=0, positions=0, nonpad=0, records=[])
    if path.exists():
        z = torch.load(path, weights_only=True)
        if spec != z['spec']:
            raise ValueError('incompatible resume')
        model.load_state_dict(z['model'])
        opt.load_state_dict(z['opt'])
        rng.set_state(z['sampler'])
        torch.set_rng_state(z['torch'])
        stats = z['stats']
    print(spec, 'resume', stats['step'])
    t0, cpu = time.monotonic(), time.process_time()
    total_loss = targets = 0
    while stats['step'] < steps and not blocked():
        i = stats['step']+1
        warm = min(200, max(1,steps//10))
        for g in opt.param_groups:
            g['lr'] = lr*min(i/warm, .55+.45*math.cos(math.pi*max(i-warm,0)/max(1,steps-warm)))
        items = [rows[j] for j in torch.randint(len(rows), (batch,), generator=rng).tolist()]
        if arm in ('M','S'):
            items[8:] = additions[(i-1)*8:i*8]
        items.sort(key=lambda r:len(r[0]))
        denom = sum(sum(v!=-100 for v in y) for x,y in items)
        opt.zero_grad(set_to_none=True)
        micro = batch//accum
        for j in range(0,batch,micro):
            x,y = batchify(items[j:j+micro])
            logits = model(x)
            loss, nll = objective(logits, y, denom, batch, weighting)
            loss.backward()
            total_loss += float(nll)
            stats['positions'] += x.numel()
            stats['nonpad'] += int(x.ne(PAD).sum())
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        opt.step()
        stats['step'] = i
        stats['targets'] += denom
        targets += denom
        if blocked() or i%100==0 or i==steps or time.monotonic()-t0>240:
            stats['records'].append(dict(step=i, train_nll=total_loss/targets))
            stats['wall_s'] += time.monotonic()-t0
            stats['cpu_s'] += time.process_time()-cpu
            print(i, total_loss/targets, stats['wall_s'], stats['nonpad']/stats['wall_s'])
            torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), sampler=rng.get_state(),
                            torch=torch.get_rng_state(), stats=stats, spec=spec), run_dir/'tmp.pt')
            os.replace(run_dir/'tmp.pt',path)
            atomic(run_dir/'summary.json', json.dumps(dict(stats, **spec),indent=2))
            total_loss = targets = 0
            t0, cpu = time.monotonic(), time.process_time()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--name', required=True)
    parser.add_argument('--size', choices=SIZES, default='small')
    parser.add_argument('--seed', type=int, default=17)
    parser.add_argument('--steps', type=int, default=4000)
    parser.add_argument('--batch', type=int, default=16)
    parser.add_argument('--accum', type=int, default=2)
    parser.add_argument('--window', type=int, default=192)
    parser.add_argument('--lr', type=float, default=.001)
    parser.add_argument('--weighting', choices=['byte','action'], default='byte')
    parser.add_argument('--arm', choices=['H','M','S'])
    run(**vars(parser.parse_args()))
