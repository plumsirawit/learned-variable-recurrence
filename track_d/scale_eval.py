"""Select on calibration NLL only, then replay the same eight proposal slots under each ranking."""
import gzip
import json
import math
import time

import torch
import torch.nn.functional as F
from .control import ROOT, SHARED, atomic, start, blocked
from .data import sha
from .dev import panel
from .formal import batchify, inputs
from .model import Config, Decoder
from .scale_panel import OUT, roots
from .metrics import paired

ARMS = ['small','pilot','long']


def load(run):
    z = torch.load(ROOT/run/'last.pt',weights_only=True,map_location='cpu')
    if z['stats']['step']!=z['spec']['steps'] or z['stats'].get('contended'):
        raise ValueError('training incomplete')
    model = Decoder(Config(**z['spec']['config']))
    model.load_state_dict(z['model'])
    if 'width_mode' in z['spec']:
        from .width import configure
        configure(model,z['spec']['width_mode'],initialize=False)
    model.eval()
    return model


@torch.inference_mode()
def nll(model, rows):
    x,y = batchify(rows)
    losses = F.cross_entropy(model(x).transpose(1,2),y, reduction='none')
    return losses.sum(1),int(y.ne(-100).sum())


def calibration(arms=ARMS, path='calibration.json', windowed=False):
    data = {(d['file'],d['decl_line']):d
            for line in gzip.open(SHARED/'mathlib_ds/dev.jsonl.gz')
            if (d:=json.loads(line))['first']}
    records = []
    for r,_ in panel(800)[288:]:
        y = data[(r['file'],r['decl_line'])]
        if y['goal']!=r['goal']:
            raise ValueError('unaligned reference')
        records.append((r['goal'],y['tactic']))
    packed = inputs(records,192)
    if len(packed)!=362:
        raise ValueError('calibration drift')
    scores = {}
    for arm in arms:
        for rate in (3,10):
            if blocked():
                raise SystemExit('paused')
            name = f'context-{arm}-{rate}' if windowed else f'scale-{arm}-{rate}'
            packed = inputs(records,int(arm) if windowed else 192)
            model = load(name)
            total = count = 0
            for i in range(0,len(packed),16):
                losses,n = nll(model,packed[i:i+16])
                total += float(losses.sum())
                count += n
            scores[name] = total/count
    family = 'context' if windowed else 'scale'
    selected = [min((f'{family}-{arm}-{lr}' for lr in (3,10)),key=scores.get) for arm in arms]
    report = dict(scores=scores,selected=selected,targets=count)
    atomic(OUT/path,json.dumps(report,indent=2))
    print(report)
    return selected


def ranking(rows, selected, path_out='rankings.json', alphabet=None):
    info = json.loads((OUT/'summary.json').read_text())
    base = set(info['base']['solved'])
    slate = {}
    for i,(row,prefix) in enumerate(rows):
        if i in base:
            continue
        path = OUT/'lexical'
        proposals = json.loads((path/f'proposal-{i}.json').read_text())
        key = sha(json.dumps(['lexical',row,prefix]).encode())
        if proposals['key']!=key or len(proposals['actions'])!=8:
            raise ValueError('stale slate')
        actions = []
        for j,(t,_) in enumerate(proposals['actions']):
            result = json.loads((path/f'check-{i}-{j}.json').read_text())
            if result['key']!=key or result['action']!=t:
                raise ValueError('slot mismatch')
            actions.append((t,result['why']=='verified',result['seconds']))
        slate[i] = actions
    cuts = (1,2,4,8)
    stats = {}
    expected = {k:len(base)+sum(1-math.comb(8-sum(r[1] for r in a),k)/math.comb(8,k)
                                for a in slate.values()) for k in cuts}
    lexical = {}
    for run in ['lexical']+selected:
        t0 = time.monotonic()
        cpu = time.process_time()
        model = load(run) if run!='lexical' else None
        wins = {k:set(base) for k in cuts}
        cost = {k:info['base']['verify_s'] for k in cuts}
        for i,actions in slate.items():
            if blocked():
                raise SystemExit('paused')
            if model is None:
                order = list(range(8))
            else:
                window = len(model.cos)-64
                if alphabet is None:
                    packed = inputs([(rows[i][0]['goal'],a[0]) for a in actions],window)
                else:
                    packed = [alphabet.example(rows[i][0]['goal'],a[0]) for a in actions]
                    if None in packed:
                        raise ValueError('oversized action')
                if len(packed)!=8:
                    # Candidates longer than the standard training limit still fit with a shorter prompt.
                    packed = []
                    for a,_,_ in actions:
                        ids = list(a.encode())
                        if len(ids)>window+63:
                            raise ValueError('candidate exceeds model context')
                        p = list(rows[i][0]['goal'].encode())[-min(window,window+63-len(ids)):] if len(ids)<window+63 else []
                        packed.append((p+[257]+ids,[-100]*len(p)+ids+[258]))
                losses,_ = nll(model,packed)
                order = losses.argsort(stable=True).tolist()
            for k in cuts:
                if any(actions[j][1] for j in order[:k]):
                    wins[k].add(i)
                cost[k] += sum(actions[j][2] for j in order[:k])
        if run=='lexical':
            lexical = wins
        if wins[8]!=base|set(info['lexical']['solved']):
            raise ValueError('inconsistent support')
        stats[run] = dict(verified={k:len(v) for k,v in wins.items()},
                          paired={k:paired(v,lexical[k]) for k,v in wins.items()},
                          verifier_s=cost,wall_s=time.monotonic()-t0,cpu_s=time.process_time()-cpu)
        print(run,stats[run]['verified'])
    atomic(OUT/path_out,json.dumps(dict(stats=stats,expected=expected,n=len(rows)),indent=2))


if __name__=='__main__':
    start()
    selected = calibration()
    ranking(roots(),selected)
