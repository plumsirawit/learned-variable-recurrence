"""Secondary E14d sensitivity and proof-set complementarity after token-aware exclusion."""
import json
from .control import blocked, start, ROOT
from .capacity_report import read
from .data import sha
from .paired_reports import compare
from .slate import OUT, CHEAP, support, POST
from .transition import mentions


def report():
    rows,ids=support()
    sites={i:rows[i][0] for i in ids}
    primary=read(ROOT/'sampling-full.json')
    events={}
    arms={}
    for arm,stats in primary['arms'].items():
        data=read(OUT/arm/'slots.json')
        old=set(data['stats']['solved']['8'])
        e={4:set(),8:set()}
        flags=0
        for i in old:
            if blocked():
                raise SystemExit('paused')
            ctx=sha(json.dumps([*rows[i],POST,32]).encode())
            for j,(key,tac) in enumerate(zip(data['keys'][str(i)],data['actions'][str(i)],strict=True)):
                rec=read(OUT/'checks'/(key+'.json'))
                if key!=sha(json.dumps([ctx,tac]).encode()) or rec['key']!=key:
                    raise ValueError('receipt mismatch')
                if rec['why']!='verified':
                    continue
                if rec['first']['why']!='verified' or rec['again']['why']!='verified':
                    raise ValueError('missing replay')
                if mentions(rows[i][0]['decl'],tac):
                    flags+=1
                    continue
                e[8].add(i)
                if j<4:
                    e[4].add(i)
        if len(old)!=stats['prefix'][-1]:
            raise ValueError('primary mismatch')
        events[arm]=e
        arms[arm]=dict(flags=flags,lost=len(old-e[8]),strict=len(e[8]))
    base=set.union(*(events[a][8] for a in (*CHEAP,'name8')))
    for arm in arms:
        arms[arm]['extra']=len(events[arm][8]-base)
    pairs={}
    for seed in (17,29):
        for draw in (0,1):
            small=events['wide-T' if (seed,draw)==(17,0) else f'draw-reference-{seed}-{draw}']
            large=events[f'draw-large-{seed}-{draw}']
            mix=small[4]|large[4]
            pairs[f'{seed}-{draw}']=dict(mix=len(mix),extra=len(mix-base),
                sizes=compare(sites,large[8],small[8]),novel=compare(sites,large[8]-base,small[8]-base))
    return dict(controls=len(base),arms=arms,pairs=pairs)


if __name__=='__main__':
    start()
    print(json.dumps(report(),indent=2))
