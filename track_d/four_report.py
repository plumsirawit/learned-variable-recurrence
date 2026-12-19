"""Validated uniform D0-E5 prefixes, prospective draws, and model mixtures."""
import json
import sys
from .control import ROOT,start
from .cutoffs import uniform,FOUR
from .cutoff_report import solved,arm
from .metrics import paired
from .valid_report import attempts,interval
from .valid import files


def report(limit):
    from transformers import AutoTokenizer
    start()
    if limit not in (1,2,3,4):
        raise ValueError(limit)
    auto=solved('symbolic')
    paths=files()
    if len(auto)!=94:
        raise ValueError('symbolic drift')
    by_model={}
    events={}
    tokens={}
    stats={}
    for kind,prior in [('Distill',95),('RL',104)]:
        tok=AutoTokenizer.from_pretrained(ROOT/kind,local_files_only=True,trust_remote_code=False)
        cases=uniform(kind,tok)
        first,info=attempts(paths,kind)
        events[kind,1]=solved(kind)
        if len(events[kind,1])!=prior:
            raise ValueError('E3 reference drift')
        tokens[kind,1]={k:v['tokens'] for k,v in first.items()}
        stats[kind]={'draw1':info}
        for slot in range(2,limit+1):
            mode=f'draw{slot}'
            data,times=arm(kind,mode,cases,tok)
            counts={}
            for i in range(0,len(paths),16):
                batch=json.loads((FOUR/f'{kind}-{mode}/batch-{i}.json').read_text())
                counts.update({r['name']:r['tokens'] for r in batch['rows']})
            if len(counts)!=244 or sum(counts.values())!=data['tokens']:
                raise ValueError('count mismatch')
            stats[kind][mode]=data
            events[kind,slot]=set(times)
            tokens[kind,slot]=counts
        by_model[kind]=[(kind,i) for i in range(1,limit+1)]
    out=dict(symbolic=len(auto),costs=stats,curves={},paired={})
    wins={}
    def coverage(label,slots):
        union=set.union(*(events[x] for x in slots))
        total=sum(sum(tokens[x].values()) for x in slots)
        gated=sum(n for x in slots for p,n in tokens[x].items() if p not in auto)
        unique=union-auto
        out['curves'][label]=dict(slots=len(slots),verified=len(union),wilson=interval(len(union),244),
                                extra=len(unique),with_symbolic=len(union|auto),tokens=total,
                                symbolic_first_tokens=gated,tokens_per_extra=gated/len(unique) if unique else None)
        wins[label]=union
    for model,slots in by_model.items():
        for j in range(1,limit+1):
            coverage(model+str(j),slots[:j])
            if j>1:
                coverage('new'+model+str(j-1),slots[1:j])
    for j in range(1,limit+1):
        out['paired'][f'RL-Distill{j}']=paired(wins['RL'+str(j)],wins['Distill'+str(j)])
    if limit>=2:
        coverage('both2',[('Distill',1),('RL',1)])
        if len(wins['both2']|auto)!=137:
            raise ValueError('E3 union drift')
    if limit>=3:
        coverage('newboth2',[('Distill',2),('RL',2)])
    if limit==4:
        coverage('both4',by_model['Distill'][:2]+by_model['RL'][:2])
    for key in ['both2','both4','newboth2']:
        if key in wins:
            for m in by_model:
                other=key.replace('both',m)
                out['paired'][key+'-'+other]=paired(wins[key],wins[other])
    return out


if __name__=='__main__':
    print(json.dumps(report(int(sys.argv[1])),indent=2))
