"""CPU transfer smoke on existing screened v2 human actions only."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from track_d.model import Decoder
from .train import FORMAL, shape, supervise, publish, compare
from .corpus import sha
from .pack import BOS, TOK

INDEX = 'ef1d246b35c849859ce8ec7b27b656e9ded247c42f05a024e66310d381366b50'


def read(path):
    if sha(path) != path.with_suffix('.sha256').read_text().strip():
        raise ValueError('checkpoint receipt')
    return torch.load(path, map_location='cpu', weights_only=True)


def transfer(parent, folder, dest):
    raise RuntimeError("Historical parents disabled under F2")
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(29)
    dest.mkdir(mode=0o700)
    binary = folder/'actions.bin'
    if sha(binary) != FORMAL or sha(binary.with_suffix('.idx')) != INDEX:
        raise ValueError('data drift')
    data = np.memmap(binary, dtype='<u2', mode='r')
    rows = []
    with binary.with_suffix('.idx').open() as f:
        for line in f:
            i, off, n, target = map(int, line.split())
            if n <= 2049:
                ids = data[off:off+n].tolist()
                if ids[0] != BOS or len(ids) != n or (supervise([ids], n-1)[1] != -100).sum() != target+1:
                    raise ValueError('mask')
                rows.append(ids)
            if len(rows) == 16:
                break
    spec = dict(parent=sha(parent), source=FORMAL, tokenizer=TOK, phase='action', order='first16-fit',
                batch=4, length=2048, steps=4, optimizer='reset-adamw-3e-5', seed=29)
    def run(name, start, stop, checkpoint):
        model = Decoder(shape(2048))
        state = read(checkpoint)
        model.load_state_dict(state['model'])
        opt = torch.optim.AdamW(model.parameters(), lr=3e-5, betas=(.9, .95), weight_decay=.1)
        if start:
            if state['spec'] != spec or state['step'] != start:
                raise ValueError('wrong resume state')
            opt.load_state_dict(state['optimizer'])
        elif (state['spec']['tokenizer'] != TOK or state['spec']['source'] != FORMAL
              or state['spec']['init'] != 'random' or state['step'] != state['spec']['steps']):
            raise ValueError('wrong lineage')
        torch.set_rng_state(state["cpu_rng"])
        del state
        targets = 0
        for step in range(start, stop):
            batch = rows[step*4:step*4+4]
            x, y = supervise(batch, max(map(len, batch))-1)
            targets += int((y != -100).sum())
            opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1, error_if_nonfinite=True)
            opt.step()
        path = dest/(name+'.pt')
        digest = publish(path, dict(spec=spec, step=stop, cursor=stop*4, model=model.state_dict(),
                                    optimizer=opt.state_dict(), cpu_rng=torch.get_rng_state(),
                                    cuda_rng=None, parent=sha(checkpoint)))
        print(json.dumps(dict(branch=name, targets=targets, sha=digest, parent=sha(checkpoint))))
        return path
    full = run('control', 0, 4, parent)
    half = run('split', 0, 2, parent)
    end = run('end', 2, 4, half)
    compare(full, end)
    print(json.dumps(dict(recovered=True)))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('parent', 'folder', 'dest'):
        p.add_argument(name, type=Path)
    transfer(**vars(p.parse_args()))
