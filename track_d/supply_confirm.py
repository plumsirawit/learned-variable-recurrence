"""E36. Reconcile same-file training slates and replay accepted selectors with new names."""
from collections import Counter
import json
import re
import sys

from .chars import read as alphabet
from .cleanup import allowed,POST
from .control import ROOT,start,blocked,atomic,SHARED
from .data import sha
from .kernel_pool import index
from .lean_workers import LeanPool
from .local_audit import check
from .local_supply import eligible,OUT,HUMAN,INV,V2,load,prefix,LIMITS
from .local_retrieval import rank
from .restarts import digest
from .transition import mentions
from .valid import files

MARKER=re.compile(r'(?i)putnam|mini.?f2f|proofnet|olympiad|benchmark|(?<![a-z])(?:imo|aime|amc)\d*\b')


def prompt(alpha,g):
    return tuple(alpha.encode(g)[-384:])


def exclusions(alpha):
    raw=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(raw)!=load(ROOT/'data_summary.json')['dev_sha']:
        raise ValueError('development set changed')
    mini=[p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0] for p in files()]
    return {prompt(alpha,g) for g in mini}|{prompt(alpha,json.loads(line)['goal']) for line in raw.splitlines()}


def paired(statuses):
    if len(statuses)<4 or statuses[:2]!=['lean_error','lean_error']:
        return False
    return 'verified' in statuses[2:] and 'lean_error' in statuses[2:]


def confirm(n):
    start()
    if n not in LIMITS:
        raise ValueError('unknown count')
    rows=load(HUMAN/'sources.json',INV)
    eligible(rows)
    data=[load(OUT/f'{i}.json') for i in range(n)]
    meta=load(OUT/f'summary-{n}.json')
    if (meta['digest']!=digest(data) or meta['inventory']!=INV or meta['manifest']!=V2 or meta['n']!=n):
        raise ValueError('collection drift')
    (OUT/'suffix').mkdir(exist_ok=True)
    alpha=alphabet()
    forbidden=exclusions(alpha)
    near,labels=index()
    count=Counter()
    results=Counter()
    candidates=[]
    seen=set()
    with LeanPool(max_workers=6) as pool:
        for lo in range(0,n,128):
            jobs={}
            ready=[]
            for i in range(lo,lo+128):
                if blocked():
                    raise SystemExit('stopped')
                rec,r=data[i],rows[i]
                if rec['source']!=digest(r) or rec['i']!=i:
                    raise ValueError('source drift')
                if rec['status']!='ready' or not paired(rec['verdicts']):
                    count['unpaired']+=1
                    continue
                decl,goal=r['decl'],r['goal']
                g=prompt(alpha,goal)
                if (g in forbidden or near(goal) or decl in labels or decl.split('.')[-1] in labels or
                    MARKER.search(' '.join([r['file'],decl,goal,r['action'],*rec['actions']]))):
                    count['screened']+=1
                    continue
                p=prefix(r)
                earlier=''.join(p.splitlines(keepends=True)[:r['line']-1])
                recent=rank(goal,earlier)[0][:8]
                if rec['actions']!=['simp','skip']+[f'simp [{k}]' for k in recent]:
                    raise ValueError('prefix reconciliation failed')
                pos=[]
                neg=[]
                for j,(s,t,status) in enumerate(zip(rec['slots'],rec['actions'],rec['verdicts'],strict=True)):
                    ok=allowed(t,decl) and not mentions(decl,t) and alpha.example(goal,t) is not None
                    if not ok:
                        if s is not None or status!='ineligible':
                            raise ValueError('safety drift')
                        continue
                    script=t+POST
                    if s!=digest(p,decl,script,32):
                        raise ValueError('script drift')
                    cold=load(OUT/'checks'/(s+'.json'))
                    if cold['key']!=s:
                        raise ValueError('stale receipt')
                    if status=='verified':
                        if j<2 or any(cold[a]['why']!='verified' for a in ('first','again')):
                            raise ValueError('check disagreement')
                        jobs[s]=(dict(decl=decl,decl_line=r['line']),p,script)
                        pos.append(j)
                    elif status=='lean_error':
                        if cold['first']['why']!='lean_error':
                            raise ValueError('unknown failure')
                        if j>=2:
                            neg.append(j)
                if not pos or not neg:
                    raise ValueError('missing comparison')
                ready.append((i,g,pos,neg))
            status=dict(pool.map(lambda item:check(OUT,item),jobs.items()))
            results.update(status.values())
            for i,g,pos,neg in ready:
                keep=[j for j in pos if status[data[i]['slots'][j]]=='verified']
                if not keep:
                    count['suffix_failed']+=1
                elif g in seen:
                    count['duplicate_prompt']+=1
                else:
                    count['eligible']+=1
                    seen.add(g)
                    candidates.append(dict(i=i,pos=keep,neg=neg))
            if (lo+128)%2048==0:
                print(lo+128,count,results,flush=True)
    if sum(count.values())!=n:
        raise ValueError('site coverage')
    txt=json.dumps(candidates)
    atomic(OUT/f'pairs-{n}.json',txt)
    report=dict(counts=count,checks=results,source=meta['digest'],pairs=sha(txt.encode()),
                alphabet=sha((ROOT/'alphabet.json').read_bytes()),files=len({rows[v['i']]['file'] for v in candidates}))
    atomic(OUT/f'audit-{n}.json',json.dumps(report))
    print(report,flush=True)


if __name__=='__main__':
    confirm(int(sys.argv[1]))
