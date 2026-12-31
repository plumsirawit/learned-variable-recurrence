"""Paired E12 counts and descriptive file-cluster intervals."""
from collections import defaultdict, Counter
import json
import random
import sys

from .control import ROOT, start
from .metrics import paired

OUT=ROOT/'replicate'


def checked(arm):
    stats=json.loads((OUT/arm/'summary.json').read_text())
    replay=json.loads((OUT/f'{arm}-replay.json').read_text())
    accepted={r['i'] for r in replay if r['again']['why']=='verified'}
    if accepted!=set(stats['solved']) or len(replay)!=stats['status'].get('verified',0):
        raise ValueError('replay disagreement')
    return replay


def interval(rows,a,b):
    groups=defaultdict(list)
    for i,r in rows.items():
        groups[r['file']].append(int(i in a)-int(i in b))
    counts=[(sum(x),len(x)) for x in groups.values()]
    randomizer=random.Random(20261219)
    diffs=[]
    for _ in range(3000):
        draw=randomizer.choices(counts,k=len(counts))
        diffs.append(100*sum(pair[0] for pair in draw)/sum(pair[1] for pair in draw))
    diffs.sort()
    return [diffs[74],diffs[2924]]


def report(arms):
    sites=json.loads((OUT/'sites.json').read_text())
    base={r['i'] for r in checked('base')}
    names=checked('names')
    wins={f'names{k}':{r['i'] for r in names if int(r['slot'].split('-')[-1])<k} for k in (1,2,4)}
    for arm in arms:
        wins[arm]={r['i'] for r in checked(arm)}
    if any(w&base for w in wins.values()):
        raise ValueError('unexpected overlap')
    summary={}
    for label,ids in [('fresh_file',range(194)),('seen_file',range(194,512)),('all',range(512))]:
        rows={i:sites[i] for i in ids}
        subset=set(ids)
        result=dict(n=len(ids),files=len({r['file'] for r in rows.values()}),base=len(base&subset),
                    extra={m:len(w&subset) for m,w in wins.items()})
        for m in arms:
            w=wins[m]
            result[m]=dict(vs_first=paired(w&subset,wins['names1']&subset),
                           file_bootstrap_diff_pp=interval(rows,w,wins['names1']),
                           beyond4=len((w-wins['names4'])&subset))
        result['pairs']={f'{a}_vs_{b}':paired(wins[a]&subset,wins[b]&subset)
                         for i,a in enumerate(arms) for b in arms[:i]}
        summary[label]=result
    return summary


if __name__=='__main__':
    start()
    print(json.dumps(report(sys.argv[1:]),indent=2))
