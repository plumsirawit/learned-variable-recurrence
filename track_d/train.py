"""Single-process supervised reference. Resume at the last committed update."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
import os
import time

import torch
import torch.nn.functional as F

from . import graphs
from .control import ROOT, atomic, blocked, start
from .model import Config, Decoder

PAD, SEP, END = 256, 257, 258


def encode(rows):
    data = [list(s.encode())+[SEP]+list(t.encode())+[END] for s,t in rows]
    m = max(map(len, data))
    ids = torch.tensor([x+[PAD]*(m-len(x)) for x in data])
    labels = ids[:, 1:].clone()
    labels[(ids[:, :-1].eq(SEP).cumsum(1) == 0) | labels.eq(PAD)] = -100
    return ids[:, :-1].contiguous(), labels


@torch.no_grad()
def evaluate(model, dev):
    model.eval()
    ids = torch.tensor([list(s.encode())+[SEP] for s,_ in dev])
    out = []
    for _ in range(4):
        y = model(ids, last=True).argmax(-1)
        out.append(y)
        ids = torch.cat((ids, y[:, None]), dim=1)
    pred = []
    for row in torch.stack(out, dim=1).tolist():
        pred.append(''.join(map(chr, row[:row.index(END)])) if END in row else '')
    n, seconds = graphs.replay(dev, pred)
    model.train()
    return dict(verified=n, replay_s=seconds,
                by_depth=[sum(p == t for (_,t),p in zip(dev, pred) if len(t)==d) for d in (1,2,3)])


def run(seed, steps, batch, lr, pause_at, name):
    start()
    torch.manual_seed(seed)
    c = Config()
    train, dev = graphs.generate()
    x, y = encode(train)
    model = Decoder(c)
    params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), betas=(.9,.95), weight_decay=.1)
    rng = torch.Generator().manual_seed(seed+1)
    spec = dict(seed=seed, steps=steps, batch=batch, lr=lr, config=asdict(c), params=params,
                data_sha256=hashlib.sha256(json.dumps([train, dev]).encode()).hexdigest())
    run_dir = ROOT / name
    run_dir.mkdir(exist_ok=True)
    path = run_dir/'last.pt'
    stats = dict(step=0, wall_s=0., cpu_s=0., targets=0, records=[])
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
    while stats['step'] < steps:
        i = stats['step']+1
        for g in opt.param_groups:
            g['lr'] = lr*min(i/50, .55+.45*math.cos(math.pi*max(i-50,0)/max(1,steps-50)))
        idx = torch.randint(len(train), (batch,), generator=rng)
        logits = model(x[idx])
        loss = F.cross_entropy(logits.flatten(0,1), y[idx].flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        opt.step()
        stats['step'] = i
        stats['targets'] += int(y[idx].ne(-100).sum())
        stop = blocked() or i == pause_at
        if stop or i%100==0 or i==steps:
            record = dict(step=i, nll=float(loss.detach()))
            if not stop and (i%300==0 or i==steps):
                record.update(evaluate(model,dev))
            stats['records'].append(record)
            stats['wall_s'] += time.monotonic()-t0
            stats['cpu_s'] += time.process_time()-cpu
            print(record, stats['wall_s'])
            torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), sampler=rng.get_state(),
                            torch=torch.get_rng_state(), stats=stats, spec=spec), run_dir/'tmp.pt')
            os.replace(run_dir/'tmp.pt',path)
            atomic(run_dir/'summary.json', json.dumps(dict(stats, **spec),indent=2))
            t0, cpu = time.monotonic(), time.process_time()
            if stop:
                break
    return model


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--name', required=True)
    parser.add_argument('--seed', type=int, default=17)
    parser.add_argument('--steps', type=int, default=1200)
    parser.add_argument('--batch', type=int, default=32)
    parser.add_argument('--lr', type=float, default=.001)
    parser.add_argument('--pause-at', type=int)
    run(**vars(parser.parse_args()))
