"""Bounded random-init dense rehearsal. DDP ranks share a global packed cursor."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

from contextlib import nullcontext
from dataclasses import asdict
import math
import os
import time

import numpy as np
import torch
import torch.distributed as dist
from torch.nn import functional as F

from track_d.model import Config, Decoder, parameter_count
from .corpus import sha
from .pack import TOK, EOS, PAD, RESPONSE

FORMAL = '08ab8501ca773786151bf8801632cfffa318a2952f7a7b394c8988d65a4aeb03'


def shape(length, tiny=False):
    return Config(16384, 128, 2, 2, 320, length) if tiny else Config(16384, 512, 8, 12, 1376, length)


def stream(data, offset, rank, batch, length, device):
    first = offset + rank*batch*length
    raw = data[first:first+batch*length+1]
    if len(raw) != batch*length+1:
        raise ValueError('end of stream')
    z = torch.from_numpy(raw.astype(np.int64)).to(device, non_blocking=True)
    return z[:-1].view(batch, length), z[1:].view(batch, length)


def supervise(examples, length):
    """One complete example per row. Loss starts at first response token, includes EOS."""
    tokens = torch.full((len(examples), length+1), PAD, dtype=torch.long)
    y = torch.full_like(tokens[:, 1:], -100)
    for i, ids in enumerate(examples):
        if (not ids or len(ids) > length+1 or ids[-1] != EOS or ids.count(RESPONSE) != 1
                or ids.index(RESPONSE) >= len(ids)-2):
            raise ValueError('invalid supervision')
        tokens[i, :len(ids)] = torch.tensor(ids)
        first = ids.index(RESPONSE)
        y[i, first:len(ids)-1] = tokens[i, first+1:len(ids)]
    return tokens[:, :-1], y


def publish(path, payload):
    # One immutable file per step. A checkpoint is visible only once its receipt exists.
    tmp = path.with_suffix('.partial')
    with tmp.open('xb') as f:
        torch.save(payload, f)
        f.flush()
        os.fsync(f.fileno())
    os.link(tmp, path)
    tmp.unlink()
    digest = sha(path)
    with path.with_suffix('.sha256').open('x') as f:
        print(digest, file=f)
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return digest


def restore(path, spec, model, opt, device):
    digest = path.with_suffix('.sha256').read_text().strip()
    if digest != sha(path):
        raise ValueError('checksum mismatch')
    state = torch.load(path, map_location='cpu', weights_only=True)
    if spec != state['spec']:
        raise ValueError('trajectory changed')
    if state['cursor'] != state['step']*spec['batch']*spec['accum']*spec['world']*spec['model']['context']:
        raise ValueError('cursor mismatch')
    model.load_state_dict(state['model'])
    opt.load_state_dict(state['optimizer'])
    torch.set_rng_state(state['cpu_rng'])
    if device.type == 'cuda':
        torch.cuda.set_rng_state(state['cuda_rng'], device)
    return state['step'], digest


def ordered_mean(model, world):
    # Reference mode for exact recovery, trading overlap and bandwidth for fixed order.
    grads = [p.grad for p in model.parameters()]
    flat = torch.cat([g.view(-1) for g in grads])
    tmp = torch.empty_like(flat)
    total = torch.zeros_like(flat)
    for source in range(world):
        if dist.get_rank() == source:
            tmp.copy_(flat)
        dist.broadcast(tmp, src=source)
        total.add_(tmp)
    total.div_(world)
    for g, chunk in zip(grads, total.split([g.numel() for g in grads])):
        g.copy_(chunk.view_as(g))


def fit(path, data, config, device, *, seed, steps, batch, accum=1, rank=0, world=1,
        resume=None, until=None, deterministic=False, factory=Decoder):
    raise RuntimeError("Historical fit disabled under F2")
    if not 1 <= steps <= 100 or parameter_count(config) > 50_000_000:
        raise ValueError('smoke budget')
    target = steps if until is None else until
    if not 1 <= target <= steps:
        raise ValueError('invalid stop')
    cuda = device.type == 'cuda'
    if cuda:
        from .guard import check
        check()
        if os.environ.get('D2_GUARD') != 'active':
            raise RuntimeError('guard required')
        torch.cuda.set_device(device)
        torch.cuda.reset_peak_memory_stats()
    torch.use_deterministic_algorithms(deterministic)
    torch.manual_seed(seed)
    base = factory(config).to(device)
    if sum(p.numel() for p in base.parameters()) != parameter_count(config):
        raise ValueError('unexpected architecture')
    ordered = world > 1 and deterministic
    net = (torch.nn.parallel.DistributedDataParallel(base, device_ids=[device.index],
            gradient_as_bucket_view=True) if world > 1 and not ordered else base)
    opt = torch.optim.AdamW(net.parameters(), lr=.0003, betas=(.9, .95), weight_decay=.1, fused=cuda)
    spec = dict(model=asdict(config), seed=seed, steps=steps, batch=batch, accum=accum,
                world=world, ordered=ordered, tokenizer=TOK, source=FORMAL, deterministic=deterministic,
                device=device.type, torch=str(torch.__version__), schedule='cosine-v1', init='random')
    begin, parent = restore(resume, spec, base, opt, device) if resume else (0, None)
    if begin >= target:
        raise ValueError('no new steps')
    stride = batch * world * config.context
    def sync():
        if world > 1:
            dist.barrier(device_ids=[device.index])
        if cuda:
            torch.cuda.synchronize()
    sync()
    start = time.monotonic()
    steady = start
    warmup = min(3, target-begin-1)
    norms = []
    for step in range(begin, target):
        if cuda:
            check()
        if step == begin+warmup:
            sync()
            steady = time.monotonic()
        lr = .0003 * min(1., (step+1)/max(1, steps*.05)) * (
            .55+.45*math.cos(math.pi*max(0, step/steps-.05)/.95))
        for group in opt.param_groups:
            group['lr'] = lr
        opt.zero_grad(set_to_none=True)
        for micro in range(accum):
            x, y = stream(data, (step*accum+micro)*stride, rank, batch, config.context, device)
            ctx = net.no_sync() if world > 1 and not ordered and micro+1 < accum else nullcontext()
            with ctx:
                with torch.autocast(device.type, torch.bfloat16, enabled=cuda):
                    logits = net(x)
                    loss = F.cross_entropy(logits.flatten(0, 1), y.flatten())
                (loss/accum).backward()
                del logits
        if ordered:
            ordered_mean(net, world)
        norms.append(float(torch.nn.utils.clip_grad_norm_(net.parameters(), 1., error_if_nonfinite=True)))
        opt.step()
    sync()
    trained = time.monotonic()
    digest = None
    if rank == 0:
        digest = publish(path, dict(spec=spec, step=target, cursor=target*accum*stride, parent=parent,
                        model=base.state_dict(), optimizer=opt.state_dict(), cpu_rng=torch.get_rng_state(),
                        cuda_rng=torch.cuda.get_rng_state() if cuda else None))
    sync()
    end = time.monotonic()
    return dict(name=path.stem, params=parameter_count(config), rank=rank, sha=digest,
                tokens=(target-begin)*stride*accum, loss=loss.item(), max_norm=max(norms),
                steady_tps=(target-begin-warmup)*stride*accum/(trained-steady),
                train_s=trained-start, save_s=end-trained, total_s=end-start,
                peak_alloc=torch.cuda.max_memory_allocated() if cuda else 0,
                peak_reserved=torch.cuda.max_memory_reserved() if cuda else 0)


def equal(a, b):
    if isinstance(a, torch.Tensor):
        return torch.equal(a, b)
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def compare(a, b):
    left, right = [torch.load(p, weights_only=True, map_location='cpu') for p in (a, b)]
    for k in ('spec', 'step', 'cursor', 'model', 'optimizer', 'cpu_rng', 'cuda_rng'):
        if not equal(left[k], right[k]):
            raise RuntimeError('resume drift: '+k)
