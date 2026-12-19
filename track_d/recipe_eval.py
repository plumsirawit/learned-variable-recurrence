"""E17 paired evaluation on the fixed E14 roots, including whole-response checks."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import time

import torch
from .capacity import OUT as CAP, PARAMS
from .capacity_metrics import train_vocab, measure_ids, score
from .capacity_panel import PANEL, study, unbalanced
from .capacity_report import phase, read
from .char_eval import calibration_rows
from .chars import read as alphabet
from .cleanup import allowed
from .context_audit import aligned, visible
from .control import ROOT, atomic, blocked, start
from .data import sha
from .dev import _compile
from .recipe_data import OUT, ARMS, STEPS, PHASE
from .replicate import generate
from .scale_eval import load
from .transition import mentions


def multiline(row, text):
    lines = text.split('\n')
    if len(lines)<2 or len(lines)>12 or '\r' in text or len(text)>512:
        return None
    name = row['decl']
    if any(not allowed(line.strip(' '),name) or mentions(name,line) for line in lines):
        return None
    return '\n  '.join(line.strip(' ') for line in lines)


def whole(rows, raw, tag):
    _, records = phase(tag)
    folder = OUT/tag
    folder.mkdir(exist_ok=True)
    def check(i):
        if blocked():
            raise SystemExit('stopped')
        row, prefix = rows[i]
        results = {}
        for run, text in raw[i].items():
            action = records[i]['checks'][records[i]['slots'][run]]
            if action['tac']!=text:
                raise ValueError('prediction drift')
            if '\n' not in text:
                if action.get('direct',{}).get('verified') and not mentions(row['decl'],text):
                    results[run] = 'single'
                continue
            script = multiline(row, text)
            if not script or unbalanced(row):
                results[run] = 'unsupported'
                continue
            key = sha(json.dumps([prefix,row['decl'],script]).encode())
            path = folder/(key+'.json')
            if not path.exists():
                first = _compile(prefix,row['decl'],script,address_gib=32)
                again = None
                if first['why']=='verified':
                    if blocked():
                        raise SystemExit('stopped')
                    again = _compile(prefix,row['decl'],script,address_gib=32)
                atomic(path,json.dumps(dict(first=first,again=again,key=key)))
            result = read(path)
            if result['key']!=key:
                raise ValueError('wrong script')
            results[run] = ('multi' if result['first']['why']=='verified' and
                            (result['again'] or {}).get('why')=='verified' else 'failed')
        return results
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = list(pool.map(check,range(len(rows))))
    atomic(folder/'whole.json',json.dumps(result))
    print(tag, {k:Counter(d.get(k,'other') for d in result) for k in raw[0]},flush=True)


def study_stage(tag):
    start()
    size = tag.split('-')[1]
    if tag not in ('recipe-'+size,'recipe-'+size+'-stage1') or size not in PARAMS:
        raise ValueError('unexpected phase')
    early = tag.endswith('-stage1')
    meta = read(OUT/'data.json')
    if sha((OUT/'data.pt').read_bytes()) != meta['sha256']:
        raise ValueError('schedule drift')
    draws = torch.load(OUT/'data.pt',weights_only=True,map_location='cpu')['draws']
    runs = {a:f'recipe-{size}-{a}' for a in ARMS}
    evaluate(tag,runs,meta,draws,early)


def evaluate(tag,runs,meta,draws,early=False,*,schedule=(PHASE,STEPS)):
    boundary,total_steps = schedule
    rows, refs = aligned()
    pairs = [(r['goal'],a) for (r,_),a in zip(rows,refs,strict=True)]
    alpha = alphabet()
    cal = calibration_rows()
    dev = [v for g,a in pairs if (v:=alpha.example(g,a))]
    if len(dev)!=484:
        raise ValueError('changed targets')
    vocab = train_vocab(alpha)
    slates = [{} for _ in rows]
    for arm,base in runs.items():
        t, cpu = time.monotonic(),time.process_time()
        run = base+('-stage1' if early else '')
        info = read(ROOT/base/'summary.json')
        if (info['step']!=total_steps or info['phase']!=boundary or
            info['data_sha256']!=meta['sha256'] or info['contended']):
            raise ValueError('incomplete or changed training')
        steps = boundary if early else total_steps
        # Unseen here means absent from action demonstrations. Other tasks can mention an ID.
        seen = set()
        sampled = draws[arm][:steps].unique().tolist()
        for j in sampled:
            if j<len(vocab):
                seen.update(vocab[j])
        model = load(run)
        metrics = dict(calibration=score(model,cal),holdout=score(model,dev))
        del model
        preds = generate(run,rows,list(range(len(rows))),output=CAP)
        totals, per_root = Counter(), []
        for i,(g,target) in enumerate(pairs):
            action, tokens = preds[i][0]
            slates[i][run] = action
            m = measure_ids(action,target,visible(alpha,alpha.encode(g)[-384:]),seen)
            m['tokens'] = tokens
            per_root.append(m)
            totals.update(m)
        timing = [read(p) for p in (CAP/f'decode-{run}').glob('*.json')]
        if len(timing)!=32:
            raise ValueError('incomplete decode')
        result = dict(run=run,seed=info['seed'],params=info['params'],ids=totals,**metrics,
                      decode_s=sum(x['wall_s'] for x in timing),
                      decode_cpu_s=sum(x['cpu_s'] for x in timing),wall_s=time.monotonic()-t,
                      cpu_s=time.process_time()-cpu)
        atomic(CAP/f'{run}-metrics.json',json.dumps(dict(summary=result,per_root=per_root)))
        print(result,flush=True)
    if not (PANEL/tag/'summary.json').exists():
        study(rows,tag,slates)
    whole(rows,slates,tag)


if __name__=='__main__':
    study_stage(sys.argv[1])
