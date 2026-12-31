"""E17 two-stage reference and optimization instrumentation. Launch via queue.sh."""
from dataclasses import asdict, replace
import json
import math
import os
import sys
import time

import torch
from .capacity import PARAMS, remaining
from .chars import read
from .control import ROOT, start, atomic
from .data import sha
from .formal import SIZES
from .gpu_fit import Guard, losses
from .mixed import check_lock, pids
from .model import Decoder
from .recipe_data import ARMS, BATCH, OUT, PHASE, SEED, STEPS
from .train import PAD
from .width import configure, groups, set_rate


def rate(step, phase=PHASE, steps=STEPS, peak=.001):
    i, length = (step, phase) if step <= phase else (step-phase, steps-phase)
    if length<2:
        raise ValueError("stage requires warmup and decay")
    warm = max(1, round(.05*length))
    return peak*min(i/warm, .55+.45*math.cos(math.pi*max(0, i-warm)/(length-warm)))


def rms(x):
    return x.detach().float().square().mean().sqrt()


class Monitor:
    def __init__(self, model, valid):
        self.values = {}
        self.handles = []
        self.weights = {'embed': model.embed.weight}
        for i in sorted({0, len(model.layers)//2, len(model.layers)-1}):
            layer = model.layers[i]
            self.weights[f'{i}.qkv'] = layer.qkv.weight
            self.weights[f'{i}.down'] = layer.down.weight

            def observe(module, args, output, idx=i):
                x, y = args[0].detach()[valid], output.detach()[valid]
                self.values[f'{idx}.input'] = rms(x)
                self.values[f'{idx}.output'] = rms(y)
                self.values[f'{idx}.residual_ratio'] = rms(y-x)/rms(x)

            self.handles.append(layer.register_forward_hook(observe))

    def before(self):
        for h in self.handles:
            h.remove()
        self.old = {k: p.detach().clone() for k, p in self.weights.items()}
        for k, p in self.weights.items():
            self.values[k+'.grad_rms'] = rms(p.grad)
            self.values[k+'.weight_rms'] = rms(p)

    def after(self):
        for k, p in self.weights.items():
            self.values[k+'.relative_step'] = rms(p.detach()-self.old[k])/self.values[k+'.weight_rms']
        result = dict(zip(self.values, torch.stack(list(self.values.values())).tolist()))
        if not all(map(math.isfinite, result.values())):
            raise ValueError('non-finite diagnostic')
        return result


@torch.inference_mode()
def panels(model, inputs):
    model.eval()
    result = {}
    for k, data in inputs.items():
        loss = count = 0
        for batch in data.split(BATCH):
            x, y = batch.long().unbind(1)
            with torch.autocast(x.device.type, dtype=torch.bfloat16, enabled=x.is_cuda):
                _, total, n = losses(model(x), x, y, False)
            loss, count = loss+total, count+n
        result[k] = float(loss/count)
    model.train()
    return result


def train(size, arm, bundle, meta, guard, *, toy=None, seed=SEED, run=None, peak=.001, mode='standard',
          schedule=(PHASE,STEPS), branch=None):
    test = toy is not None
    if test:
        cfg, phase, steps, folder = toy
    else:
        cfg = replace(SIZES[size], context=512, vocab=read().size)
        phase, steps = schedule
        if phase<2 or steps-phase<2 or (schedule!=(PHASE,STEPS) and not run):
            raise ValueError('invalid or unnamed schedule')
        folder = ROOT/(run or f'recipe-{size}-{arm}')
    begin = time.monotonic()
    folder.mkdir(exist_ok=True)
    path = folder/'last.pt'
    torch.manual_seed(seed)
    data = bundle['data']
    device = data.device
    model = Decoder(cfg).to(device)
    ratios = configure(model,mode,initialize=True) if mode!='standard' else {}
    ids = bundle['draws'][arm]
    if ids.shape != (steps, BATCH):
        raise ValueError('incompatible schedule')
    params = sum(p.numel() for p in model.parameters())
    if not test and params != PARAMS[size]:
        raise ValueError('size drift')
    spec = dict(config=asdict(cfg), params=params, seed=seed, steps=steps, phase=phase,
                lr=peak, batch=BATCH, window=384, objective=arm, alphabet=meta['alphabet'],
                data_sha256=meta['sha256'], precision='fp32' if test else 'bf16')

    if mode!='standard':
        spec['width_mode'] = mode

    if branch is not None:
        source,identity,dense_peak = branch
        if sha(source.read_bytes()) != identity:
            raise ValueError('dense checkpoint drift')
        spec.update(dense_parent=identity,dense_peak=dense_peak)

    def optimizer():
        parameters = groups(model,ratios) if ratios else model.parameters()
        return torch.optim.AdamW(parameters, betas=(.9,.95), weight_decay=.1, fused=not test)

    opt = optimizer()
    stats = dict(step=0, wall_s=0., cpu_s=0., targets=0, nonpad=0, positions=0, contended=False,
                 setup_s=0., peak_bytes=0, records=[], probes=[], save_s=0.)
    if path.exists():
        state = torch.load(path, weights_only=True, map_location='cpu')
        if state['spec'] != spec or state['stats']['contended']:
            raise ValueError('incompatible state')
        model.load_state_dict(state['model'])
        opt.load_state_dict(state['opt'])
        stats = state['stats']
        torch.set_rng_state(state['rng'])
        if not test:
            torch.cuda.set_rng_state(state['cuda_rng'])
        del state
    elif branch is not None:
        # The reference already resets AdamW at the dense boundary. Reuse weights only.
        state = torch.load(source, weights_only=True, map_location='cpu')
        expected = {k:v for k,v in spec.items() if k not in ('dense_parent','dense_peak')}
        expected.update(steps=phase,lr=dense_peak)
        stats = state['stats']
        if (state['spec'] != expected or stats['step']!=phase or stats['contended']
                or stats['records'][-1]['step']!=phase):
            raise ValueError('unmatched dense parent')
        model.load_state_dict(state['model'])
        stats['inherited'] = {k:stats[k] for k in ('wall_s','cpu_s','targets','nonpad','positions',
                                                    'setup_s','peak_bytes','save_s')}
        del state
    else:
        stats['initial'] = panels(model, bundle['panels'])
    if not test:
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
    stats['setup_s'] += time.monotonic()-begin
    window = torch.zeros(6, device=device, dtype=torch.float64)
    t0, cpu, prev = time.monotonic(), time.process_time(), stats['step']
    for j in range(prev, steps):
        i = j+1
        if j == phase:
            opt = optimizer()
        set_rate(opt,rate(i, phase, steps, peak))
        x, y = data[ids[j]].long().unbind(1)
        opt.zero_grad(set_to_none=True)
        mark = i in (1, phase, phase+1, steps) or i%400 == 0
        if mark:
            monitor = Monitor(model, x.ne(PAD))
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=not test):
            obj, total, n = losses(model(x), x, y, False)
        obj.backward()
        if mark:
            monitor.before()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        opt.step()
        if mark:
            stats['probes'].append(dict(step=i, lr=rate(i,phase,steps,peak), norm=float(norm),
                                        **monitor.after()))
            del monitor
        window[:5] += torch.stack([total, n, x.ne(PAD).sum(), norm, norm.gt(1)])
        window[5] = torch.maximum(window[5], norm)
        stop = guard.stop()
        if stop or i%400 == 0 or i in (phase, steps):
            loss, count, tokens, grad, clipped, max_grad = window.tolist()
            score = panels(model, bundle['panels'])
            if not all(map(math.isfinite, [loss/count, *score.values()])):
                raise ValueError('unstable')
            stats['step'] = i
            stats['wall_s'] += time.monotonic()-t0
            stats['cpu_s'] += time.process_time()-cpu
            stats['targets'] += int(count)
            stats['nonpad'] += int(tokens)
            stats['positions'] += (i-prev)*x.numel()
            stats['contended'] |= guard.failed
            if not test:
                stats['peak_bytes'] = max(stats['peak_bytes'], torch.cuda.max_memory_allocated())
            rec = dict(step=i, updates=i-prev, objective_nll=loss/count, grad_mean=grad/(i-prev),
                       grad_max=max_grad, clipped=int(clipped), targets=int(count), **score)
            stats['records'].append(rec)
            print(folder.name, rec, round(stats['wall_s'],2), flush=True)
            prev = i
            window.zero_()
            save = time.monotonic()
            torch.save(dict(spec=spec, stats=stats, model=model.state_dict(), opt=opt.state_dict(),
                            rng=torch.get_rng_state(), cuda_rng=None if test else torch.cuda.get_rng_state()),
                       folder/'tmp.pt')
            if i == phase:
                # Keep an immutable, inference-only copy before action-only training.
                stage = folder.with_name(folder.name+'-stage1')
                stage.mkdir(exist_ok=True)
                torch.save(dict(spec=dict(spec, steps=i), stats=stats, model=model.state_dict()),
                           stage/'tmp.pt')
                os.replace(stage/'tmp.pt', stage/'last.pt')
            os.replace(folder/'tmp.pt', path)
            stats['save_s'] += time.monotonic()-save
            atomic(folder/'summary.json', json.dumps(dict(stats,**spec), indent=2))
            if stop:
                raise SystemExit('paused, interrupted or budget reached')
            t0, cpu = time.monotonic(), time.process_time()
    if not test:
        for k in ('targets','nonpad'):
            if stats[k] != sum(stage[k] for stage in meta['draws'][arm]):
                raise ValueError('exposure mismatch')


def main(scenario):
    start()
    check_lock()
    size = scenario.removeprefix('recipe-')
    if size not in PARAMS or pids():
        raise SystemExit('invalid size or occupied')
    guard = Guard(min(remaining(), 1550))
    if guard.stop() or torch.cuda.device_count()!=1 or not torch.cuda.is_bf16_supported():
        raise SystemExit('budget, coordination or GPU')
    torch.cuda.set_per_process_memory_fraction(.65)
    meta = json.loads((OUT/'data.json').read_text())
    path = OUT/'data.pt'
    if meta['sha256'] != sha(path.read_bytes()) or meta['alphabet'] != sha((ROOT/'alphabet.json').read_bytes()):
        raise ValueError('data drift')
    bundle = torch.load(path, map_location='cuda', weights_only=True)
    for arm in ARMS:
        if guard.stop():
            raise SystemExit('paused or out of time')
        train(size, arm, bundle, meta, guard)
        torch.cuda.empty_cache()


if __name__=='__main__':
    main(*sys.argv[1:])
