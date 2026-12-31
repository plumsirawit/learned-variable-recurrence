"""Select by calibration only. Do not read the E14 evaluation panel here."""
from statistics import mean
import json
from .capacity import OUT, name, check_run
from .control import start, blocked, atomic
from .char_eval import calibration_rows
from .scale_eval import load,nll


def score(records,arm,seed,rate):
    check_run(arm,seed,rate)
    model=load(name(arm,seed,rate))
    losses=count=0
    for i in range(0,len(records),16):
        if blocked():
            raise SystemExit('paused')
        loss,n=nll(model,records[i:i+16])
        losses+=float(loss.sum())
        count+=n
    if count!=10706:
        raise ValueError('reference changed')
    return losses/count


def select():
    start()
    records=calibration_rows()
    scores={}
    rates={}
    for arm in ('reference','large','compute'):
        scores[arm]={lr:score(records,arm,17,lr) for lr in (3,10)}
        rates[arm]=min(scores[arm],key=scores[arm].get)
        print(arm,scores[arm],rates[arm],flush=True)
    metrics=check_run('large',17,rates['large'])['records']
    recent=[r['train_nll'] for r in metrics if r['step']>11000]
    earlier=[r['train_nll'] for r in metrics if 10000<r['step']<=11000]
    extend=(mean(recent)<=.98*mean(earlier) or scores['large'][rates['large']]<scores['compute'][rates['compute']])
    report=dict(scores=scores,rates=rates,recent=mean(recent),earlier=mean(earlier),extend=extend)
    atomic(OUT/'calibration.json',json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    select()
