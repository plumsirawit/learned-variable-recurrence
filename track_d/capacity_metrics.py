"""E14 frozen calibration, generalization and CPU decoding costs."""
from collections import Counter
import gzip
import json
import sys
import time
import torch

from lvr.leanlex import lex
from .capacity import OUT, ARMS, V2, check_run, name
from .capacity_panel import roots, study, PANEL
from .chars import read
from .control import ROOT, SHARED, atomic, start, blocked
from .data import sha
from .replicate import generate
from .scale_eval import load,nll
from .char_eval import calibration_rows

SKIP={'by','only','at','with','in','using','fun','from','show','have','where','let','_','do'}


def identifiers(text):
    return [v for k,v in lex(text) if k=='ID']


def arguments(text):
    return Counter(v for v in identifiers(text)[1:] if v not in SKIP)


def reference(rows):
    refs={(d['file'],d['decl_line']):d for line in gzip.open(SHARED/'mathlib_ds/dev.jsonl.gz')
          if (d:=json.loads(line))['first']}
    results=[]
    for r,p in rows:
        ref=refs[r['file'],r['decl_line']]
        if ref['goal']!=r['goal']:
            raise ValueError('misaligned human target')
        results.append(ref['tactic'])
    return results


def train_vocab(alphabet,dataset=V2):
    raw=(dataset/'pairs.json').read_bytes()
    if sha(raw)!=json.loads((dataset/'data_summary.json').read_text())['pairs_sha256']:
        raise ValueError('changed pool')
    vocab=[]
    for i,(g,a) in enumerate(json.loads(raw)):
        if i%4096==0 and blocked():
            raise SystemExit('paused')
        if len(alphabet.encode(a))<=127:
            vocab.append(set(arguments(a)))
    if len(vocab)!=(223421 if dataset==V2 else 88243):
        raise ValueError('pool drift')
    return vocab


def seen_ids(vocab,seed,steps):
    generator=torch.Generator().manual_seed(20261211+seed-17)
    samples=torch.randint(len(vocab),(steps,32),generator=generator)
    path='exposure.json' if len(vocab)==223421 else 'exposure-v1.json'
    exposure=json.loads((OUT/path).read_text())[f'{seed}-{steps}']
    if sha(samples.numpy().tobytes())!=exposure['draw_sha']:
        raise ValueError('wrong draws')
    seen=set()
    for index in samples.unique().tolist():
        seen.update(vocab[index])
    return seen


def measure_ids(action,target,visible,seen):
    want=arguments(target)
    pred=arguments(action)
    both=want&pred
    a,b=identifiers(action),identifiers(target)
    metrics=Counter(exact=int(action==target),head=int(bool(a and b and a[0]==b[0])),
                    nonempty=int(bool(action)),id_exact=int(bool(want) and want==pred),
                    id_targets=int(bool(want)))
    for tag,bag in [('pred',pred),('true',want),('hit',both)]:
        metrics[tag]=sum(bag.values())
        metrics[tag+'_visible']=sum(n for w,n in bag.items() if w in visible)
        metrics[tag+'_unseen']=sum(n for w,n in bag.items() if w not in seen)
    return metrics


def score(model,examples):
    total=0.
    count=0
    for i in range(0,len(examples),16):
        if blocked():
            raise SystemExit('paused')
        losses,n=nll(model,examples[i:i+16])
        total+=float(losses.sum())
        count+=n
    return dict(nll=total/count,targets=count,n=len(examples))


def names(stage):
    config=json.loads((OUT/'calibration.json').read_text())
    rates=config['rates']
    if stage in ('alternate','alternate-pair'):
        if rates!={'reference':10,'large':10,'compute':3}:
            raise ValueError('incorrect selector')
        return [(arm,17 if stage=='alternate' else 29,13-rates[arm]) for arm in ('reference','large','compute')]
    if stage in ('v1','v1-paired'):
        seed=17 if stage=='v1' else 29
        v1=json.loads((OUT/'v1-selection.json').read_text())
        return [('v1-reference',seed,10),('v1-large',seed,v1['rate'])]
    if stage in ('primary','paired'):
        seed=17 if stage=='primary' else 29
        return [(a,seed,rates[a]) for a in ('reference','large','compute')]
    if stage=='more' and config['extend']:
        return [('more-'+arm,17,rates[arm]) for arm in ('reference','large')]
    raise ValueError(stage)


def wait_trained(stage,limit_s=7200,poll_s=60):
    # The trainer saves metadata atomically at every checkpoint, including partial states.
    deadline=time.monotonic()+limit_s
    for arm,seed,rate in names(stage):
        path=ROOT/name(arm,seed,rate)/'summary.json'
        target=ARMS[arm][1]
        while True:
            if blocked():
                raise SystemExit('paused')
            if path.exists():
                info=json.loads(path.read_text())
                if info['contended'] or info['steps']!=target or info['step']>target:
                    raise ValueError('invalid checkpoint')
                if info['step']==target:
                    check_run(arm,seed,rate)
                    break
            if time.monotonic()>=deadline:
                raise SystemExit('checkpoint not ready')
            time.sleep(poll_s)


def predictions(stage,rows):
    arms=names(stage)
    alphabet=read()
    refs=reference(rows)
    holdout=[xy for ((r,p),ref) in zip(rows,refs,strict=True) if (xy:=alphabet.example(r['goal'],ref))]
    calibration=calibration_rows()
    vocab=train_vocab(alphabet,ROOT if stage.startswith("v1") else V2)
    slates=[{} for r,p in rows]
    for arm,seed,rate in arms:
        t=time.monotonic()
        cpu=time.process_time()
        run=name(arm,seed,rate)
        meta=check_run(arm,seed,rate)
        model=load(run)
        seen=seen_ids(vocab,seed,meta['steps'])
        scores=dict(calibration=score(model,calibration),holdout=score(model,holdout))
        del model
        preds=generate(run,rows,list(range(len(rows))),output=OUT)
        ids=Counter()
        per_root=[]
        for i,((r,p),target) in enumerate(zip(rows,refs,strict=True)):
            action,tokens=preds[i][0]
            slates[i][run]=action
            suffix=alphabet.encode(r['goal'])[-384:]
            while True:
                try:
                    visible=set(identifiers(alphabet.decode(suffix)))
                    break
                except UnicodeDecodeError:
                    suffix=suffix[1:]
            stats=measure_ids(action,target,visible,seen)
            stats['tokens']=tokens
            per_root.append(stats)
            ids.update(stats)
        timing=[json.loads(p.read_text()) for p in sorted((OUT/f'decode-{run}').glob('*.json'))]
        summary=dict(run=run,seed=seed,params=meta['params'],ids=ids,**scores,
                     decode_s=sum(b['wall_s'] for b in timing),decode_cpu_s=sum(b['cpu_s'] for b in timing),
                     wall_s=time.monotonic()-t,cpu_s=time.process_time()-cpu)
        atomic(OUT/f'{run}-metrics.json',json.dumps(dict(summary=summary,per_root=per_root)))
        print(summary,flush=True)
    return slates


if __name__=='__main__':
    start()
    phase=sys.argv[1]
    wait_trained(phase)
    rows=roots()
    info=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode())) for r,p in rows]
    if json.loads((PANEL/'sites.json').read_text())!=info:
        raise ValueError('changed support')
    slates=predictions(phase,rows)
    study(rows,phase,slates)
