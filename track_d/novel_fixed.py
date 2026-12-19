"""Post-acquisition attribution on the union of E15 additional roots only."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from .cleanup import allowed
from .control import start, atomic
from .dev import _compile
from .novel import OUT, SITE_SHA, load, key, prefix, ensure, sources, proposals
from .novel_report import report
from .transition import mentions

TACTICS=('rfl','simp','grind','aesop')
ARMS=('S17','S29','B')


def main():
    start()
    records=report(ARMS)
    rows=sources()
    hits={a:set(load(OUT/a/'verified.json')['wins']) for a in ('H','F',*ARMS)}
    base=hits['H']|hits['F']
    union=set.union(*(hits[k] for k in ARMS))-base
    if len(union)!=records['union']-len(base) or len(union)!=41:
        raise ValueError('changed sample')
    dest=OUT/'attribution'
    dest.mkdir(exist_ok=True)
    jobs=sorted((j,t) for j in union for t in TACTICS)
    def check(item):
        ensure()
        j,t=item
        i,row=rows[j]
        name=row['decl']
        if not allowed(t,name) or mentions(name,t):
            return 'excluded'
        k=key([i,row,t])
        path=dest/(k+'.json')
        if not path.exists():
            p=prefix(row)
            if p is None:
                raise ValueError('prefix unavailable')
            first=_compile(p,name,t,address_gib=32)
            again=None
            if first['why']=='verified':
                ensure()
                again=_compile(p,name,t,address_gib=32)
            atomic(path,json.dumps(dict(key=k,first=first,again=again)))
        rec=load(path)
        if rec['key']!=k:
            raise ValueError('key mismatch')
        if rec['first']['why']!='verified':
            return rec['first']['why']
        return 'verified' if (rec['again'] or {}).get('why')=='verified' else 'replay_failure'
    with ThreadPoolExecutor(max_workers=4) as pool:
        status=dict(zip(jobs,pool.map(check,jobs),strict=True))
    covered={j for (j,t),why in status.items() if why=='verified'}
    out=dict(sites=SITE_SHA,union_extra=len(union),covered=len(covered),
             counts=Counter(status.values()),by_tactic=Counter(t for (j,t),why in status.items()
             if why=='verified'),remaining=sorted(union-covered),arms={})
    for a in ARMS:
        actions=proposals(a,rows)
        new=hits[a]-base-covered
        out['arms'][a]=dict(remaining=len(new),distinct=len({actions[j] for j in new}),
                            files=len({rows[j][1]['file'] for j in new}),
                            heads=Counter(actions[j].split()[0] for j in new))
    print(out,flush=True)
    atomic(dest/'summary.json',json.dumps(out,indent=2))


if __name__=='__main__':
    main()
