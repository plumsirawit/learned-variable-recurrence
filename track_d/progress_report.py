"""Supplementary audited E14 transitions and controls, including skip + finisher."""
from collections import Counter
import json
import sys
from .capacity import name
from .capacity_metrics import names
from .capacity_report import FIXED,PANEL,extract,phase,read,summarize
from .control import start
from .replication_report import interval
from .transition import CACHE


def support(records,arm,checks):
    actions=extract(records,arm)
    _,events=summarize(actions)
    audit=checks.get(arm,{})
    expected={str(i):a['diagnostic']['status'] for i,a in enumerate(actions)
              if a['diagnostic']['status'] in ('changed','unchanged')}
    if expected!={i:s['probe'] for i,s in audit.items()}:
        raise ValueError('incomplete audit')
    accepted={int(i) for i,s in audit.items() if s['audit']=='open'}
    changed=accepted&events['changed']
    direct=events['direct']
    combined=events['combined']
    rejected=Counter(s['audit'] for s in audit.values() if s['audit']!='open')
    counts=dict(rejected=rejected,changed=len(changed),open=len(accepted),
                unchanged=len(accepted-changed),applicable=len(direct|accepted),
                progress=len(direct|changed),post_outside_audit=len(combined-direct-changed),
                split=sum(actions[i]['diagnostic']['goals']>1 for i in changed),
                raw_closed_fail=sum(a['diagnostic']['status']=='closed' and i not in direct
                                    for i,a in enumerate(actions)))
    return counts,dict(changed=changed,progress=direct|changed,applicable=direct|accepted,
                       combined=combined,direct=direct)


def report(stages):
    alternate={'alternate','alternate-pair'}
    if alternate.intersection(stages) and set(stages)-alternate:
        raise ValueError('report alternate rates separately')
    sites=dict(enumerate(read(PANEL/'sites.json')))
    if len(sites)!=512:
        raise ValueError('panel size')
    summary=read(PANEL/'finisher/summary.json')
    skip=set(summary['solved'])
    if summary['n']!=512:
        raise ValueError('finisher incomplete')
    for i in skip:
        rec=read(PANEL/f'finisher/{i}.json')
        if not rec['verified'] or any(rec[k]['why']!='verified' for k in ('first','again')):
            raise ValueError('finisher invalid')
    output=dict(skip=len(skip),arms={},paired={})
    events={}
    for tag in ['controls',*stages]:
        _,records=phase(tag)
        checks=read(CACHE/(tag+'.json'))
        arms=FIXED if tag=='controls' else [name(*args) for args in names(tag)]
        for arm in arms:
            output['arms'][arm],events[arm]=support(records,arm,checks)
        if tag=='controls':
            full=set.union(*(events[k]['combined'] for k in FIXED))
            base=full|skip
            output.update(primary=len(full),expanded=len(base))
    for arm,e in events.items():
        beyond=e['combined']-base
        output['arms'][arm].update(beyond_skip=len(e['combined']-skip),
            beyond_expanded=len(beyond),post_only_new=len(beyond-e['direct']))
    runs={(a,s):name(a,s,r) for stage in stages for a,s,r in names(stage)}
    for seed in (17,29):
        for a,b in [('large','reference'),('compute','reference'),('more-large','large'),
                    ('more-reference','reference'),('more-large','more-reference'),
                    ('v1-large','v1-reference'),('large','v1-large'),('reference','v1-reference')]:
            if (a,seed) not in runs or (b,seed) not in runs:
                continue
            deltas={}
            for k in ('changed','applicable','progress','combined'):
                x,y=(events[runs[t,seed]][k] for t in (a,b))
                deltas[k]=dict(delta=len(x)-len(y),interval_pp=interval(sites,x,y))
            output['paired'][f'{a}-{b}-{seed}']=deltas
    return output


if __name__=='__main__':
    start()
    print(json.dumps(report(sys.argv[1:]),indent=2))
