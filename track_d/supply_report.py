"""Cold-checked supply, overlaps and acquisition cost on the frozen E11 train panel."""
from collections import Counter
import json
from .chars import read
from .control import ROOT,start,blocked
from .data import sha
from .dev import BASE
from .supply import OUT,actions,train_roots,N
from .transition import mentions


def load(path):
    return json.loads(path.read_text())


def summary(rows,arm):
    folder=OUT/arm
    expected=load(folder/'summary.json')
    proposals=actions(arm,rows)
    alphabet=read()
    eligible={}
    verified=set()
    for i,((row,prefix),tac) in enumerate(zip(rows,proposals,strict=True)):
        if blocked():
            raise SystemExit('interrupted')
        rec=load(folder/f'check-{i}.json')
        if rec['key']!=sha(json.dumps([row,prefix,tac,arm]).encode()) or tac!=rec['tac']:
            raise ValueError('wrong source')
        if rec['why']=='verified':
            if rec['first']['why']!='verified' or rec['again']['why']!='verified':
                raise ValueError('missing cold replay')
            verified.add(i)
            if alphabet.example(row['goal'],tac) is not None:
                eligible[i]=tac
        if rec['eligible']!=(i in eligible):
            raise ValueError('eligibility mismatch')
    if (len(verified)!=expected['verified'] or len(eligible)!=expected['eligible'] or
            len(set(eligible.values()))!=expected['distinct_targets']):
        raise ValueError('count mismatch')
    if arm in ('S','B'):
        batches=[load(folder/f'batch-{i}.json') for i in range(0,N,16)]
        examples=[s for b in batches for s in b['rows']]
        expected.update(gen_s=sum(b['gen_s'] for b in batches),gen_cpu_s=sum(b['cpu_s'] for b in batches),
            peak_bytes=max(b['peak_bytes'] for b in batches),reason=Counter(s['reason'] for s in examples),
            prompt_tokens=sum(s['prompt_tokens'] for s in examples),tokens=sum(s['tokens'] for s in examples))
    expected['same_name']=sum(mentions(rows[i][0]['decl'],a) for i,a in eligible.items())
    return eligible,expected


def report():
    rows=train_roots()
    correction=load(ROOT/'yield-screen/reconciled.json')
    recheck=load(ROOT/'recheck.json')
    if correction['key']!=recheck['stats']['key']:
        raise ValueError('misaligned E2')
    fixed=set()
    for i in range(N):
        r=load(ROOT/f'yield-screen/{i}.json')
        if r['key']!=correction['key']:
            raise ValueError('wrong E2 screen')
        checks=r['attempts'][1:]
        if tuple(a['tactic'] for a in checks)!=BASE:
            raise ValueError('changed controls')
        if any(correction['reruns'].get(f'{i}-{j}',a)['why']=='verified'
               for j,a in enumerate(checks,1)):
            fixed.add(i)
    if len(fixed)!=98 or fixed!={r['index'] for r in recheck['replay'] if r['why']=='verified'}:
        raise ValueError('missing verified E2 controls')
    result=dict(e2_fixed=len(fixed))
    arms={}
    for arm in ('H','F','S','B'):
        arms[arm],result[arm]=summary(rows,arm)
    fixed.update(arms['F'])
    result['fixed_union']=len(fixed)
    for arm in ['H','S','B']:
        ids=set(arms[arm])
        new=ids-fixed
        result[arm].update(beyond_fixed=len(new),beyond_human_fixed=len(new-arms['H'].keys()),
            exclusive=len(new-set.union(*(set(v) for k,v in arms.items() if k!=arm))),
            unique_new_actions=len(set(arms[arm].values())-set(arms['H'].values())),
            heads=Counter(a.split()[0] for a in arms[arm].values()).most_common(6))
    return result


if __name__=='__main__':
    start()
    print(json.dumps(report(),indent=2))
