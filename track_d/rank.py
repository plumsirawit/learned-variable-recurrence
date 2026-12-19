"""Offline action selection on a fully measured four-action slate."""
import itertools
import json
import sys
import time
import torch
import torch.nn.functional as F

from .control import ROOT, atomic, start, blocked
from .dev import BASE, N, panel
from .formal import inputs, batchify
from .metrics import read, paired
from .model import Config, Decoder
from .data import sha


@torch.inference_mode()
def score(run):
    start()
    t0 = time.monotonic()
    attempts,_ = read('controls')
    data = panel()
    if [sha(s.encode()) for _,s in data] != [r['sha256'] for r in attempts]:
        raise ValueError('panel drift')
    z = torch.load(ROOT/run/'last.pt', weights_only=True)
    if z['stats']['step']!=z['spec']['steps']:
        raise ValueError('incomplete')
    model = Decoder(Config(**z['spec']['config']))
    model.load_state_dict(z['model'])
    model.eval()
    slates = []
    for row,_ in data:
        if blocked():
            raise SystemExit('interrupted')
        x,y = batchify(inputs([(row['goal'],a) for a in BASE],z['spec']['window']))
        nll = F.cross_entropy(model(x).transpose(1,2),y,reduction='none').sum(1)
        slates.append(nll.argsort(stable=True).tolist())

    def replay(order):
        return {i for i,(r,slate) in enumerate(zip(attempts,order,strict=True))
                if any(r['attempts'][j]['why']=='verified' for j in slate)}

    summary = dict(run=run,n=N,elapsed_s=time.monotonic()-t0,cpu_s=time.process_time())
    for k in (1,2):
        fixed = {','.join(BASE[j] for j in s):replay([s]*N) for s in itertools.combinations(range(4),k)}
        best = max(fixed.values(),key=len)
        order = [s[:k] for s in slates]
        chosen = replay(order)
        permuted = [len(replay(order[offset:]+order[:offset])) for offset in range(1,N)]
        summary[k] = dict(verified=len(chosen),fixed={k:len(v) for k,v in fixed.items()},
                          selected={a:sum(j in s for s in order) for j,a in enumerate(BASE)},
                          cyclic_mean=sum(permuted)/len(permuted), vs_best=paired(chosen,best))
    print(summary)
    atomic(ROOT/run/'rank.json', json.dumps(summary,indent=2))


if __name__ == '__main__':
    score(sys.argv[1])
