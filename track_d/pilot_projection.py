"""E52. Arithmetic sizing only. No student, GPU, scheduler or permissions changes."""
from dataclasses import asdict
import json
import math
import statistics

from .control import ROOT,atomic,start
from .data import sha
from .model import Config,parameter_count
from .novel import load
from .subterms import OUT as SUB

OUT=ROOT/'pilot-arithmetic'
TARGET=Config(vocab=543,width=768,heads=12,depth=16,hidden=2048,context=512)
POSITIONS=32*512
DENSE=math.ceil(250_000_000/POSITIONS)
ACTION=12000


def size(c,steps):
    n=parameter_count(c)
    d=steps*POSITIONS
    return dict(config=asdict(c),n=n,embedding=c.width*c.vocab,steps=steps,slots=d,
                pf=6*n*d/1e15,adam_gib=16*n/2**30,state_gib=12*n/2**30,
                per_run_disk_gib=28*n/2**30)


def observe(name):
    path=ROOT/name/'summary.json'
    s=load(path)
    cfg=Config(**s['config'])
    n=parameter_count(cfg)
    if (s['step']!=9600 or s['positions']!=9600*POSITIONS or s['params']!=n or s['contended']
        or s['batch']!=32 or s['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())):
        raise ValueError('reference mismatch')
    elapsed=s['wall_s']+s['save_s']
    return dict(name=name,sha=sha(path.read_bytes()),n=n,rate=s['positions']/elapsed,
                peak=s['peak_bytes'],seconds=elapsed,save=s['save_s'],width=cfg.width,
                layers=cfg.depth,flops=6*n*s['positions']/elapsed)


def budget(rate,matched_rate):
    steps=DENSE+ACTION
    n=parameter_count(TARGET)
    baseline=38236160
    extra=round(n*steps/baseline)
    main=2*steps*POSITIONS/rate/3600
    paired=2*steps*POSITIONS/matched_rate/3600
    screen=(3*1200+600)*POSITIONS*(1/rate+1/matched_rate)/3600
    matched=2*extra*POSITIONS/matched_rate/3600
    return dict(pilot=main,same_data=paired,screen=screen,core=main+paired+screen,
                additional_compute=matched,matched_steps=extra,requested=math.ceil((main+paired+screen)*1.2+3))


def main():
    start()
    OUT.mkdir(exist_ok=True)
    observations={s:[observe(f'{p}-{s}-{seed}-{m}') for seed in (29,41)
                  for p,m in [('joint','broad'),('kernel','expanded')]] for s in ('pilot','large')}
    target=size(TARGET,ACTION+DENSE)
    forecasts={}
    baseline=statistics.median(r['rate'] for r in observations['large'])
    for group,rows in observations.items():
        throughput=statistics.median(r['flops'] for r in rows)/(6*target['n'])
        projections=[]
        for r in rows:
            other=r['peak']-16*r['n']
            # Scale all remaining live memory including non-activation costs.
            projections.append((16*target['n']+other*TARGET.width*TARGET.depth/r['width']/r['layers'])/2**30)
        forecasts[group]=dict(positions_per_s=throughput,peak_gib=max(projections),
                              budget=budget(throughput,baseline))
    span=load(SUB/'overlap.json')
    result=dict(reference=observations,projection=forecasts,target=target,
                dense=DENSE*POSITIONS,action=ACTION*POSITIONS,one_pass=span['combined'],
                passes=DENSE*POSITIONS/span['combined'],source=sha((SUB/'overlap.json').read_bytes()))
    print(target,DENSE,forecasts)
    atomic(OUT/'estimate.json',json.dumps(result,indent=2))


if __name__=='__main__':
    main()
