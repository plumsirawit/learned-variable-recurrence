"""E36. Enumerate and verify local alternatives in approved training prefixes."""
from collections import Counter
import json
import sys
import time

from .chars import read as alphabet
from .cleanup import allowed,POST
from .control import ROOT,start,blocked,atomic
from .data import REV,split_of
from .kernel_pool import index
from .lean_workers import LeanPool
from .local_retrieval import HEADER
from .novel import HUMAN,INV,V2,load,prefix
from .restarts import digest,verify
from .transition import mentions

OUT=ROOT/'local-supply'
LIMITS=(256,2048,16384)


def names(p,r):
    lines=p.splitlines(keepends=True)
    i=r['line']-1
    if not 0<=i<len(lines) or not lines[i].startswith(('theorem '+r['decl'],'lemma '+r['decl'])):
        raise ValueError('wrong source range')
    seq=[m[1] for m in HEADER.finditer(''.join(lines[:i]))]
    return list(dict.fromkeys(reversed(seq)))[:8]


def eligible(rows):
    meta=load(ROOT/'data-v2/trace_manifest.json',V2)
    sources={p:oid for p,oid,h in meta['inputs']}
    if meta['revision']!=REV or len(sources)!=3760 or len(rows)!=16384:
        raise ValueError('training frontier drift')
    for r in rows:
        if split_of(r['file'])!='train' or sources.get(r['file'])!=r['oid']:
            raise ValueError('not approved training prefix')


def attempt(data):
    return verify(data,OUT)['why']


def submit(pool,rows,lo,hi,near,labels,alpha):
    jobs={}
    inputs=[]
    for i in range(lo,hi):
        if blocked():
            raise SystemExit('paused')
        r=rows[i]
        decl=r['decl']
        rec=dict(i=i,source=digest(r),status='pending')
        inputs.append(rec)
        p=prefix(r)
        if not p:
            rec.update(status='header')
            continue
        if near(r['goal']) or decl in labels or decl.split('.')[-1] in labels:
            rec.update(status='overlap')
            continue
        slates=['simp','skip']+[f'simp [{q}]' for q in names(p,r)]
        slots=[]
        for t in slates:
            if (not allowed(t,decl) or mentions(decl,t) or alpha.example(r['goal'],t) is None):
                slots.append(None)
                continue
            script=t+POST
            key=digest(p,decl,script,32)
            slots.append(key)
            jobs[key]=(key,p,decl,script)
        rec.update(status='ready',actions=slates,slots=slots)
    reasons=dict(zip(jobs,pool.map(attempt,jobs.values()),strict=True))
    for rec in inputs:
        if rec['status']=='ready':
            rec['verdicts']=[reasons[q] if q else 'ineligible' for q in rec['slots']]
        f=OUT/f"{rec['i']}.json"
        if f.exists():
            if load(f)!=rec:
                raise ValueError('changed site')
        else:
            atomic(f,json.dumps(rec))
    return inputs


def counts(data,rows):
    stats=Counter()
    why=Counter()
    for rec in data:
        stats[rec['status']]+=1
        if rec['status']!='ready':
            continue
        verdicts=rec['verdicts']
        why.update(verdicts)
        alternatives=verdicts[2:]
        positive=[k+2 for k,x in enumerate(alternatives) if x=='verified']
        if not positive:
            continue
        stats['any']+=1
        stats['unique_success']+=len(positive)==1
        stats['paired']+='lean_error' in alternatives
        if verdicts[:2]!=['lean_error','lean_error']:
            continue
        stats['extra']+=1
        human=rows[rec['i']]['action']
        stats['novel_string']+=all(rec['actions'][j]!=human for j in positive)
        stats['extra_paired']+='lean_error' in alternatives
    return stats,why


def main(n):
    start()
    if n not in LIMITS:
        raise ValueError('limit')
    j=LIMITS.index(n)
    (OUT/'checks').mkdir(parents=True,exist_ok=True)
    rows=load(HUMAN/'sources.json',INV)
    eligible(rows)
    near,labels=index()
    alpha=alphabet()
    records=[]
    begin=time.monotonic()
    prior=LIMITS[j-1] if j else 0
    if prior and not (OUT/f'summary-{prior}.json').is_file():
        raise ValueError('missing pilot')
    with LeanPool(max_workers=6) as pool:
        for lo in range(0,n,128):
            records.extend(submit(pool,rows,lo,lo+128,near,labels,alpha))
            if lo%512==0 or lo+128==n:
                print(lo+128,counts(records,rows),round(time.monotonic()-begin,2),flush=True)
    stats,why=counts(records,rows)
    out=dict(inventory=INV,manifest=V2,n=n,prior=prior,stats=stats,verdicts=why,digest=digest(records))
    atomic(OUT/f'summary-{n}.json',json.dumps(out))


if __name__=='__main__':
    main(int(sys.argv[1]))
