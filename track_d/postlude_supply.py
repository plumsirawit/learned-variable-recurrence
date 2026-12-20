"""E54. Measure extra verified teacher and student supply with a common finisher."""
from collections import Counter
import json
import sys
from .chars import read as alphabet
from .cleanup import POST,allowed
from .context_supply import VISIBLE,INPUTS
from .control import ROOT,atomic,start,blocked
from .group_supply import OUT as WIDE,SOURCE
from .lean_workers import LeanPool
from .local_audit import check
from .local_supply import OUT as OLD,eligible
from .novel import OUT as ORIGINAL,HUMAN,INV,SITE_SHA,N,sources,proposals,key,prefix,load
from .restarts import digest,verify
from .supply_confirm import exclusions,prompt,MARKER
from .transition import mentions

OUT=ROOT/'postlude-supply'
WIDE_HASH='ace38c46495fa586000d6e05a27d887971f5f51232f5c3434de524a56c251b29'
ARMS=('H','F','B','S17','S29')


def inventory(n):
    if n not in (1024,N):
        raise ValueError('bounds')
    rows=load(HUMAN/'sources.json',INV)
    eligible(rows)
    old=[load(OLD/f'{i}.json') for i in range(len(rows))]
    prior=load(WIDE/'summary-16384.json',WIDE_HASH)
    wide=[load(WIDE/f'{i}.json') for i in range(len(rows)) if (WIDE/f'{i}.json').is_file()]
    if digest(old)!=SOURCE or digest(wide)!=prior['records']:
        raise ValueError('training inventory')
    wide={r['i']:r for r in wide}
    human={x['i'] for x in load(VISIBLE/'inputs.json',INPUTS)}
    pool=sources()
    pred={a:proposals(a,pool) for a in ARMS}
    for a,v in pred.items():
        z=load(ORIGINAL/a/'verified.json')
        if z['actions_sha']!=key(v) or z['sites']!=SITE_SHA:
            raise ValueError('changed rollouts')
    alpha=alphabet()
    prohibited=exclusions(alpha)
    seen=set()
    for j,(i,r) in enumerate(pool[:n]):
        if blocked():
            raise SystemExit('paused')
        if i not in wide or i not in human:
            continue
        o,w=old[i],wide[i]
        h=prompt(alpha,r['goal'])
        if (h in prohibited or h in seen or o['source']!=digest(r) or w['source']!=digest(r)
            or o['verdicts'][:2]!=['lean_error','lean_error'] or r!=rows[i]):
            raise ValueError('source identity')
        seen.add(h)
        base='verified' in o['verdicts'] or any(t['pos'] for t in w['labels'].values())
        site=dict(i=i,source=digest(r),base=bool(base),actions={},slots={})
        p=prefix(r)
        for a in ARMS:
            t=pred[a][j]
            if (MARKER.search(t) or not allowed(t,r['decl']) or mentions(r['decl'],t)
                or alpha.example(r['goal'],t) is None):
                site['slots'][a]=None
                continue
            s=digest(p,r['decl'],t+POST,32)
            site['actions'][s]=t
            site['slots'][a]=s
        yield site,r,p


def measure(records):
    found={k:[] for k in ARMS}
    extra={k:[] for k in ARMS[2:]}
    reasons={k:Counter() for k in ARMS}
    stats=Counter()
    for rec in records:
        v=rec['verdicts']
        stats['ready']+=1
        stats['retrieved']+=rec['base']
        clean=not rec['base'] and v['H']==v['F']=='lean_error'
        stats['clean']+=clean
        stats['base']+=int(rec['base'] or v['H']=='verified' or v['F']=='verified')
        for arm in ARMS:
            reasons[arm][v[arm]]+=1
            if v[arm]=='verified':
                found[arm].append(rec)
                if clean:
                    extra[arm].append(rec)
    both={r['i'] for arm in ('S17','S29') for r in extra[arm]}
    teacher={r['i'] for r in extra['B']}
    letters={r['actions'][r['slots'][a]] for a,rs in extra.items() for r in rs}
    return dict(counts=stats,reasons=reasons,teacher=len(teacher),students=len(both),union=len(teacher|both),
                overlap=len(teacher&both),distinct=len(letters),extra={a:len(v) for a,v in extra.items()})


def main(n):
    start()
    for sub in ('checks','suffix'):
        (OUT/sub).mkdir(parents=True,exist_ok=True)
    with LeanPool(5) as pool:
        batch=[]
        records=[]
        counts=Counter()
        def flush():
            jobs={}
            source={}
            for rec,r,p in batch:
                for s,t in rec['actions'].items():
                    jobs[s]=(s,p,r['decl'],t+POST)
                    source[s]=(dict(r,decl_line=r['line']),p,t+POST)
            verdict=dict(zip(jobs,pool.map(lambda d:verify(d,OUT),jobs.values()),strict=True))
            wins={k:source[k] for k,v in verdict.items() if v['why']=='verified'}
            status=dict(pool.map(lambda item:check(OUT,item),wins.items()))
            if any(t!='verified' for t in status.values()) or len(status)!=len(wins):
                raise ValueError('suffix failed')
            counts.update(z['why'] for z in verdict.values())
            if counts['failed_replay']:
                raise ValueError('replay failed')
            for rec,r,p in batch:
                rec['verdicts']={a:verdict[s]['why'] if s else 'excluded' for a,s in rec['slots'].items()}
                records.append(rec)
            batch.clear()
            print(len(records),counts,flush=True)
        for entry in inventory(n):
            batch.append(entry)
            if len(batch)>=256:
                flush()
        if batch:
            flush()
    out=measure(records)
    out.update(receipts=counts,n=n,sites=SITE_SHA,wide=WIDE_HASH,records=digest(records))
    atomic(OUT/f'rows-{n}.json',json.dumps(records))
    atomic(OUT/f'report-{n}.json',json.dumps(out,indent=2))
    print(out)


if __name__=='__main__':
    main(int(sys.argv[1]))
