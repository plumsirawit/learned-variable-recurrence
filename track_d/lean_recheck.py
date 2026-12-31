"""E25b: verify E24 names again with the measured CPU pool. No proof credit."""
from collections import Counter
import json
from .control import ROOT, atomic, start
from .lean_workers import profile
from .restarts import OUT, read, study, support, simp, digest


def main():
    start()
    n,cpus=profile()
    folder=ROOT/'lean-throughput'/f'names-{n}'
    tasks,_=support()
    actions={k:[a for a,_ in simp(r,i)] for k,(i,r,p,o) in tasks.items()}
    baseline=read(OUT/'names.json')
    if baseline['actions']!=digest(actions):
        raise ValueError('drift')
    if not (folder/'names.json').exists():
        study('names',tasks,actions,folder)
    run=read(folder/'names.json')
    for k in ['slots','panels','actions']:
        if run[k]!=baseline[k]:
            raise ValueError(k)
    counts=Counter()
    changed=[]
    for key in sorted({k for row in run['slots'].values() for k in row if k}):
        def verdict(path):
            data=read(path/'checks'/(key+'.json'))
            if data['key']!=key:
                raise ValueError('key drift')
            return data['first']['why']+'/'+(data['again'] or {}).get('why','-')
        before,after=verdict(OUT),verdict(folder)
        counts[before+' -> '+after]+=1
        if before!=after:
            changed.append(key)
    report=dict(workers=n,counts=counts,changed=changed,baseline_s=baseline['wall_s'],
                measured_s=run['wall_s'],ratio=baseline['wall_s']/run['wall_s'])
    print(report)
    atomic(folder/'comparison.json',json.dumps(report,indent=2))


if __name__=='__main__':
    main()
