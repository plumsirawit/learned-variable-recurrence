"""Summarize fixed D1 action slots with per-root checks and paired controls."""
import json
import math
from collections import Counter
from pathlib import Path

from .control import ROOT
from .dev import BASE,N


def read(run):
    path = ROOT / ('dev-'+run+('-v2' if run=='controls' else ''))
    stats = json.loads((path/'summary.json').read_text())
    rows = [json.loads((path/f'{i}.json').read_text()) for i in range(N)]
    if len(set((r['file'],r['line']) for r in rows)) != N:
        raise ValueError('duplicate root')
    n = len(BASE) if run=='controls' else 1
    for r in rows:
        a = r['attempts']
        if len(a)!=n or (run=='controls' and tuple(x['tactic'] for x in a)!=BASE):
            raise ValueError('unexpected action slate')
    solved = {i for i,r in enumerate(rows) if any(x['why']=='verified' for x in r['attempts'])}
    if sorted(solved)!=stats['solved']:
        raise ValueError('inconsistent solved ids')
    return rows,stats


def paired(a,b):
    gained,lost = len(a-b),len(b-a)
    n = gained+lost
    p = min(1., 2.*sum(math.comb(n,i) for i in range(min(gained,lost)+1))/2**n)
    return dict(gained=gained,lost=lost,shared=len(a & b),union=len(a | b),exact_p=p)


def report(run):
    ctrl,cstats = read('controls')
    rows,stats = read(run)
    if [r['sha256'] for r in ctrl]!=[r['sha256'] for r in rows]:
        raise ValueError('prefix mismatch')
    controls = {t:{i for i,r in enumerate(ctrl) if r['attempts'][j]['why']=='verified'}
                for j,t in enumerate(BASE)}
    controls['union']=set(cstats['solved'])
    solved = set(stats['solved'])
    actions = [r['attempts'][0] for r in rows]
    pred = json.loads((ROOT/('dev-'+run)/'pred.json').read_text())
    return dict(run=run,n=N,verified=len(solved),controls={k:len(v) for k,v in controls.items()},
                paired={k:paired(solved,v) for k,v in controls.items()},
                status=Counter(a['why'] for a in actions),
                unique=len({a['tactic'] for a in actions}),empty=sum(not a['tactic'] for a in actions),
                tokens=sum(a['tokens'] for a in actions),generation_s=pred['gen_s'],
                verifier_s=stats['verify_s'],cpu_s=stats['cpu'],wall_s=stats['wall'],
                control_verifier_s=cstats['verify_s'],control_cpu_s=cstats['cpu'])


if __name__ == '__main__':
    import sys
    print(json.dumps(report(sys.argv[1]),indent=2))
