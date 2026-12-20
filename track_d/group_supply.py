"""E42. Incremental verified demonstration yield from exact retrieval on training only."""
from collections import Counter
import json
import sys

from .chars import read as alphabet
from .cleanup import allowed,POST
from .control import ROOT,start,blocked,atomic
from .data import sha
from .kernel_pool import index
from .lean_workers import LeanPool
from .local_audit import check
from .local_supply import eligible,OUT as OLD,HUMAN,INV,V2,load,prefix
from .local_retrieval import HEADER
from .premise_groups import exact,groups
from .restarts import digest,verify
from .supply_confirm import prompt,exclusions,MARKER
from .transition import mentions

OUT=ROOT/'group-supply'
SOURCE='377c2ad57bf9227199e69e07b03f855f3355499114f5b26f7e104e400cb49daa'


def labels(slots,why):
    return {key:[s for s in slots if s and why[s]==target]
            for key,target in [('pos','verified'),('neg','lean_error')]}


def slates(r,p):
    lines=p.splitlines(keepends=True)
    past=''.join(lines[:r['line']-1])
    names=list(dict.fromkeys(reversed([m[1] for m in HEADER.finditer(past)])))
    order=exact(r['goal'],names)
    return {'one':groups(order,1),'four':groups(order,4)}


def evaluate(pool,records,jobs,old):
    def run(item):
        s,(v,_,_)=item
        if s in old and not (OLD/'checks'/(s+'.json')).exists():
            raise ValueError('missing E36 receipt')
        result=verify(v,OLD if s in old else OUT)
        if s in old and result['why']!=old[s]:
            raise ValueError('changed E36 verdict')
        return s,result['why']
    why=dict(pool.map(run,jobs.items()))
    replay={s:(r,p,v[-1]) for s,(v,r,p) in jobs.items() if why[s]=='verified'}
    status=dict(pool.map(lambda item:check(OUT,item),replay.items()))
    if any(x!='verified' for x in status.values()) or set(status)!=set(replay):
        raise ValueError('suffix failed')
    for rec in records:
        rec['labels']={tag:labels(seq,why) for tag,seq in rec['slots'].items()}
        path=OUT/f"{rec['i']}.json"
        if path.exists():
            if rec!=load(path):
                raise ValueError('replay changed')
        else:
            atomic(path,json.dumps(rec))
    return Counter(why.values()),Counter(v for s,v in why.items() if s not in old)


def summarize(records,rows,alpha,baseline):
    summary={}
    for tag in ('one','four','either'):
        pos=set()
        scripts=set()
        novel=set()
        same=set()
        cross=set()
        for rec in records:
            i=rec['i']
            g=prompt(alpha,rows[i]['goal'])
            items=rec['labels']
            arms=items.values() if tag=='either' else [items[tag]]
            keep={s for arm in arms for s in arm['pos']}
            if keep:
                pos.add(g)
                scripts.update(keep)
                if any(rec['actions'][s]!=rows[i]['action'] for s in keep):
                    novel.add(g)
                if any(a['pos'] and a['neg'] for a in arms):
                    same.add(g)
                if any(a['neg'] for a in items.values()):
                    cross.add(g)
        summary[tag]=dict(sites=len(pos),scripts=len(scripts),different=len(novel),paired=len(same),
                          new=len(same-baseline),union=len(same|baseline),cross=len(cross),
                          new_cross=len(cross-baseline))
    return summary


def main(n):
    start()
    if n not in (2048,16384):
        raise ValueError('unsupported sample')
    if n==16384 and load(OUT/'summary-2048.json')['arms']['either']['new']<20:
        raise ValueError('low yield')
    for name in ('checks','suffix'):
        (OUT/name).mkdir(parents=True,exist_ok=True)
    rows=load(HUMAN/'sources.json',INV)
    eligible(rows)
    audit=load(OLD/'audit-16384.json')
    history=[load(OLD/f'{i}.json') for i in range(len(rows))]
    if (digest(history)!=SOURCE or audit['source']!=SOURCE or
            audit['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())):
        raise ValueError('E36 identity')
    a=alphabet()
    baseline={prompt(a,rows[t['i']]['goal']) for t in load(OLD/'pairs-16384.json',audit['pairs']) if t['i']<n}
    if len(baseline)!={2048:111,16384:940}[n]:
        raise ValueError('E36 baseline')
    near,labels_seen=index()
    blocked_prompts=exclusions(a)
    seen=set()
    screened,verdicts,cold=Counter(),Counter(),Counter()
    accepted=[]
    with LeanPool(max_workers=5) as pool:
        for lo in range(0,n,256):
            records,jobs,old=[],{},{}
            for i in range(lo,lo+256):
                if blocked():
                    raise SystemExit('stopped')
                r,prior=rows[i],history[i]
                if prior['source']!=digest(r) or prior['i']!=i:
                    raise ValueError('training row drift')
                if prior['status']!='ready' or prior['verdicts'][:2]!=['lean_error','lean_error']:
                    screened['source_or_control']+=1
                    continue
                decl,g=r['decl'],r['goal']
                h=prompt(a,g)
                if h in blocked_prompts or near(g) or decl in labels_seen or decl.split('.')[-1] in labels_seen:
                    screened['overlap']+=1
                    continue
                p=prefix(r)
                candidates=slates(r,p)
                if MARKER.search(' '.join([r['file'],decl,g,r['action'],*prior['actions'],
                                           *candidates['one'],*candidates['four']])):
                    screened['marker']+=1
                    continue
                if h in seen:
                    screened['duplicate']+=1
                    continue
                seen.add(h)
                rec=dict(i=i,source=digest(r),slots={},actions={})
                records.append(rec)
                old.update((s,v) for s,v in zip(prior['slots'],prior['verdicts'],strict=True) if s)
                for tag,acts in candidates.items():
                    slots=rec['slots'][tag]=[]
                    for t in acts:
                        if not t or not allowed(t,decl) or mentions(decl,t) or a.example(g,t) is None:
                            screened['empty_or_ineligible_slots']+=1
                            slots.append(None)
                            continue
                        script=t+POST
                        s=digest(p,decl,script,32)
                        slots.append(s)
                        rec['actions'][s]=t
                        jobs[s]=((s,p,decl,script),dict(decl=decl,decl_line=r['line']),p)
            full,new=evaluate(pool,records,jobs,old)
            verdicts.update(full)
            cold.update(new)
            accepted.extend(records)
            print(lo+256,len(accepted),cold,flush=True)
    out=dict(inventory=INV,manifest=V2,alphabet=audit['alphabet'],source=SOURCE,n=n,baseline=len(baseline),
             ready=len(accepted),screened=screened,cold=cold,total=verdicts,records=digest(accepted),
             arms=summarize(accepted,rows,a,baseline))
    atomic(OUT/f'summary-{n}.json',json.dumps(out,indent=2))
    print(out,flush=True)


if __name__=='__main__':
    main(int(sys.argv[1]))
