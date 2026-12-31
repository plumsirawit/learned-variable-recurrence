"""E15 supply. Recheck proof receipts and separate additional roots from new actions."""
from collections import Counter
import json
import sys

from .control import start
from .novel import OUT, HUMAN, N, SITE_SHA, ensure, key, load, proposals, sources


def generation(arm):
    batches=[load(OUT/arm/f'batch-{j}.json') for j in range(0,N,16)]
    return dict(tokens=sum(r['tokens'] for x in batches for r in x['rows']),
                reasons=Counter(r['reason'] for x in batches for r in x['rows']),
                seconds=sum(x['gen_s'] for x in batches),
                cpu_s=sum(x['cpu_s'] for x in batches),peak=max(x['peak_bytes'] for x in batches))


def report(arms):
    rows=sources()
    results={}
    solved={}
    actual={}
    for arm in ('H','F',*arms):
        ensure()
        rec=load(OUT/arm/'verified.json')
        actions=proposals(arm,rows)
        if rec['actions_sha']!=key(actions) or rec['sites']!=SITE_SHA:
            raise ValueError('misaligned arm')
        wins=set(rec['wins'])
        if (len(wins)!=rec['stats']['verified'] or len(actions)!=N or
                sum(rec['stats']['counts'].values())!=N):
            raise ValueError('invalid totals')
        for j in wins:
            ensure()
            i,row=rows[j]
            k=key(row) if arm=='H' else key([i,row,actions[j]])
            check=load(HUMAN/f'{i}.json' if arm=='H' else OUT/'checks'/(k+'.json'))
            if (check['key']!=k or check['why']!='verified' or
                    any(check[w]['why']!='verified' for w in ('first','again'))):
                raise ValueError('missing verified receipt')
        stats=rec['stats']
        solved[arm]=wins
        actual[arm]={(i,actions[i]) for i in wins}
        freq=Counter(actions[i] for i in wins)
        if len(freq)!=stats['distinct']:
            raise ValueError('distinct count drift')
        stats['top_frequency']=max(freq.values(),default=0)
        stats['files']=len({rows[i][1]['file'] for i in wins})
        if arm in arms:
            stats['generation']=generation(arm)
            extra=wins-(solved['H']|solved['F'])
            stats.update(extra=len(extra),extra_actions=len({actions[i] for i in extra}),
                         different_from_both=len(actual[arm]-(actual['H']|actual['F'])),
                         eligible=len(wins)>=50 and len(freq)>=5 and len(extra)>=10,
                         extra_files=len({rows[i][1]['file'] for i in extra}),
                         cpu_per_extra=stats['cpu_s']/len(extra) if extra else None,
                         gen_s_per_extra=stats['generation']['seconds']/len(extra) if extra else None)
        results[arm]=stats
    base=solved['H']|solved['F']
    pairs={a+'-'+b:dict(shared=len(solved[a]&solved[b]),shared_attempts=len(actual[a]&actual[b]),
                             union=len(solved[a]|solved[b]),extra=len((solved[a]|solved[b])-base))
           for a in solved for b in solved if a<b}
    return dict(sites=N,base=len(base),union=len(set.union(*solved.values())),results=results,pairs=pairs)


if __name__=='__main__':
    start()
    print(json.dumps(report([] if sys.argv[1:]==['controls'] else ['S17','S29','B']),indent=2))
