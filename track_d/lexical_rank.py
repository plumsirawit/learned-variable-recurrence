"""E35. Cheap goal-aware orderings over the exact E34 slates."""
import json
import re
import time

from lvr.leanlex import lex
from .control import start,atomic,ROOT,blocked
from .chars import read as alphabet
from .local_retrieval import OUT as CACHE,read,digest,panel,rank
from .prefix_rank import PANELS,OUT as RANK
from .prefix_report import summarize,interval

OUT=ROOT/'lexical-rank'
ARMS=('exact','pieces','grams','header')


def pieces(word):
    parts=re.split(r"[_.']|(?<=[a-z])(?=[A-Z])",word)
    return {p.casefold() for p in parts if len(p)>1}


def grams(text):
    s=''.join(text.casefold().split())
    return {s[j:j+3] for j in range(len(s)-2)}


def overlap(a,b):
    return 2*len(a&b)/(len(a)+len(b) or 1)


def order(r,p):
    past=''.join(p.splitlines(keepends=True)[:r['decl_line']-1])
    names,ranking=rank(r['goal'],past)
    names=names[:8]
    goal=r['goal'].rsplit('⊢',1)[-1]
    words={s for k,s in lex(goal) if k=='ID'}
    leaves={s.split('.')[-1] for s in words}
    grams_goal=grams(goal)
    parts=set().union(*map(pieces,words))
    rankers=dict(exact=lambda s:int(s in words or s.split('.')[-1] in leaves),
                 pieces=lambda s:overlap(pieces(s),parts),grams=lambda s:overlap(grams(s),grams_goal),
                 header=lambda s:-ranking.index(s))
    return names,{k:sorted(range(len(names)),key=lambda j:fn(names[j]),reverse=True)+list(range(len(names),8))
                  for k,fn in rankers.items()}


def report(key):
    rows=panel(key)
    sites={i:r for i,(r,p) in enumerate(rows)}
    t,cpu=time.monotonic(),time.process_time()
    slates=[]
    orders={a:[] for a in ARMS}
    for r,p in rows:
        if blocked():
            raise SystemExit('paused')
        names,v=order(r,p)
        slates.append(([f'simp [{n}]' for n in names]+['']*8)[:8])
        for a in ARMS:
            orders[a].append(v[a])
    result=dict(wall=time.monotonic()-t,cpu=time.process_time()-cpu,
                orders=digest(orders),arms={})
    saved=read(CACHE/key/'recent.json')
    audit=read(CACHE/key/'audit-suffix.json')
    if (digest({str(i):v for i,v in enumerate(slates)})!=saved['actions'] or
        audit['sites']!=digest([digest(r,p) for r,p in rows])):
        raise ValueError('slate identity')
    recs=[]
    for i in sites:
        candidates=[]
        for s in saved['slots'][str(i)]:
            if s is None:
                candidates.append(None)
                continue
            v=read(CACHE/key/'checks'/(s+'.json'))
            win=v['first']['why']=='verified'
            if v['key']!=s or (win and (v['again']['why']!='verified' or
                    read(CACHE/key/'suffix'/(s+'.json'))['result']['why']!='verified')):
                raise ValueError('acceptance changed')
            candidates.append((win,v['first']['seconds']+(v['again'] or {}).get('seconds',0)))
        recs.append(candidates)
    base=set(audit['baseline'])
    ref=read(RANK/f'{key}-report.json')
    alpha=alphabet()
    for seed in (29,41):
        tag=f'{key}-{seed}-pilot-C'
        losses=read(RANK/(tag+'.json'))['values']
        orders[tag]=[sorted(range(8),key=lambda j:values[j]/(len(alpha.encode(ts[j]))+1)
                            if values[j] is not None else float('inf'))
                     for ts,values in zip(slates,losses,strict=True)]
    events={}
    for a,v in orders.items():
        curve,wins=summarize(v,recs,base)
        if sorted(wins[-1])!=audit['winners']['recent']:
            raise ValueError('saturation')
        if a in ref['arms'] and any((x['total'],x['extra'])!=(y['total'],y['extra'])
                                     for x,y in zip(curve,ref['arms'][a]['mean'],strict=True)):
            raise ValueError('neural drift')
        result['arms'][a]=curve
        events[a]=wins[0]
    result['comparisons']={}
    for seed in (29,41):
        tag=f'{key}-{seed}-pilot-C'
        a=events[tag]
        for arm in ARMS:
            b=events[arm]
            result['comparisons'][tag+' vs '+arm]=dict(wins=len(a-b),losses=len(b-a),interval=interval(sites,a,b),
                                                      extra_interval=interval(sites,a-base,b-base))
    atomic(OUT/(key+'.json'),json.dumps(result,indent=2))
    print(key,result['cpu'],{k:[(x['total'],x['extra']) for x in v] for k,v in result['arms'].items()})


if __name__=='__main__':
    start()
    OUT.mkdir(exist_ok=True)
    for key in PANELS:
        report(key)
