"""E14 retrospective exposure audit. Frozen no-update fits on disjoint train rows."""
import json
import time
import torch
from .capacity import OUT,V2,check_run,name
from .capacity_metrics import score,names
from .chars import read
from .control import ROOT,atomic,blocked,start
from .data import sha
from .scale_eval import load


def supports(seed, rows, targets, exposure, n=512):
    generator=torch.Generator().manual_seed(20261211+seed-17)
    schedule=torch.randint(len(rows),(24000,32),generator=generator)
    for steps in (3556,12000,24000):
        sample=schedule[:steps]
        if steps==24000 and seed==29:
            continue
        if sha(sample.numpy().tobytes())!=exposure[f'{seed}-{steps}']['draw_sha']:
            raise ValueError('schedule drift')
    early=schedule[:3556].unique()
    never=torch.where(torch.bincount(schedule.flatten(),minlength=len(rows))==0)[0]
    gen=torch.Generator().manual_seed(920261219+seed)
    indices={k:u[torch.randperm(len(u),generator=gen)[:n]].tolist()
             for k,u in [('early',early),('never',never)]}
    selected={k:[rows[j] for j in ids] for k,ids in indices.items()}
    counts={}
    for step in (3556,12000,24000):
        ids=schedule[:step].flatten()
        freq=torch.bincount(ids,minlength=len(rows))
        seen={targets[j] for j in freq.nonzero().flatten().tolist()}
        counts[step]=dict(unique_actions=len(seen),unique_pairs=int(freq.gt(0).sum()),
                          repeated_target=sum(targets[j] in seen for j in indices['never']),
                          early_draws=int(freq[indices['early']].sum()))
    return selected,dict(counts=counts,eligible=int(len(never)),sample_sha=sha(json.dumps(indices).encode()))


def main():
    start()
    raw=(V2/'pairs.json').read_bytes()
    if sha(raw)!=json.loads((V2/'data_summary.json').read_text())['pairs_sha256']:
        raise ValueError('v2 drift')
    chars=read()
    rows, targets=[],[]
    for i,(goal,tactic) in enumerate(json.loads(raw)):
        if i%2048==0 and blocked():
            raise SystemExit('stopped')
        if (v:=chars.example(goal,tactic)):
            rows.append(v)
            targets.append(tactic)
    if len(rows)!=223421:
        raise ValueError('population drift')
    exposure=json.loads((OUT/'exposure.json').read_text())
    dest=ROOT/'exposure-audit'
    dest.mkdir(exist_ok=True)
    for seed,stages in [(17,['primary','more','alternate']),(29,['paired','alternate-pair'])]:
        panel,info=supports(seed,rows,targets,exposure)
        atomic(dest/f'panel-{seed}.json',json.dumps(info,indent=2))
        for tag in stages:
            for arm,s,rate in names(tag):
                if s!=seed or blocked():
                    raise SystemExit('bad seed or stopped')
                run=name(arm,s,rate)
                meta=check_run(arm,s,rate)
                result=dest/(run+'.json')
                key=sha((ROOT/run/'last.pt').read_bytes()+info['sample_sha'].encode())
                if result.exists():
                    if json.loads(result.read_text())['key']!=key:
                        raise ValueError('stale cache')
                    continue
                t, c=time.monotonic(),time.process_time()
                model=load(run)
                scores={k:score(model,b) for k,b in panel.items()}
                record=dict(key=key,step=meta['steps'],seed=seed,run=run,scores=scores,
                            wall_s=time.monotonic()-t,cpu_s=time.process_time()-c)
                atomic(result,json.dumps(record,indent=2))
                print(run,[(k,round(x['nll'],5)) for k,x in scores.items()],flush=True)


if __name__=='__main__':
    main()
