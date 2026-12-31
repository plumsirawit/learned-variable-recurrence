"""E34. Compare ranks under an identical proposal set. All scripts already checked."""
import json
import math
import sys
from .control import start,atomic,blocked,ROOT
from .chars import read as alphabet
from .data import sha
from .local_retrieval import OUT as CACHE,read,digest
from .prefix_rank import prepare,SEEDS,SIZES,MODES,OUT,model_name
from .replication_report import interval
from .local_retrieval import panel

CUTS=(1,2,4,8)


def expected(n,wins,k):
    taken=min(k,n)
    return 1-math.comb(n-wins,taken)/math.comb(n,taken)


def summarize(order,recs,base):
    results=[]
    events=[]
    for k in CUTS:
        won=set()
        calls=early=0
        seconds=0.
        for i,v in enumerate(order):
            for j in v[:k]:
                r=recs[i][j]
                if not r:
                    continue
                calls+=1
                if i in won:
                    continue
                early+=1
                seconds+=r[1]
                if r[0]:
                    won.add(i)
        results.append(dict(k=k,total=len(won),extra=len(won-base),calls=calls,early=early,seconds=seconds))
        events.append(won)
    return results,events


def report(key,context="true"):
    start()
    folder=CACHE/key
    audited=read(folder/'audit-suffix.json')
    base=set(audited['baseline'])
    raw=read(folder/'recent.json')
    info,cases=prepare(key,context)
    label=key if context=="true" else context+"-"+key
    if (audited['sites']!=digest([r['site'] for r in info]) or
        raw['actions']!=digest({str(i):r['acts'] for i,r in enumerate(info)}) or
        set(audited['outcomes'])!={'verified'}):
        raise ValueError('recent receipts')
    sites={i:r for i,(r,p) in enumerate(panel(key))}
    alpha=alphabet()
    recs=[]
    lens=[]
    random=[dict(total=0.,extra=0.) for k in CUTS]
    for i,row in enumerate(info):
        acc=[]
        lengths=[len(alpha.encode(t))+1 if t else 0 for t in row['acts']]
        lens.append(lengths)
        saved=raw['slots'][str(i)]
        if len(saved)!=8 or len(set(v for v in saved if v))!=sum(bool(v) for v in saved):
            raise ValueError('duplicate or missing slots')
        for script in saved:
            if script is None:
                acc.append(None)
                continue
            check=read(folder/'checks'/(script+'.json'))
            good=check['first']['why']=='verified'
            if good and (check['again']['why']!='verified' or
                         read(folder/'suffix'/(script+'.json'))['result']['why']!='verified'):
                raise ValueError('unconfirmed')
            acc.append((good,check['first']['seconds']+(check['again'] or {}).get('seconds',0.)))
        recs.append(acc)
        for k,d in zip(CUTS,random):
            p=expected(sum(bool(n) for n in lengths),sum(int(bool(r and r[0])) for r in acc),k)
            d['total']+=p
            if i not in base:
                d['extra']+=p
    recent,events=summarize([range(8) for r in info],recs,base)
    if sorted(events[-1])!=audited['winners']['recent']:
        raise ValueError('different coverage')
    out=dict(panel=key,random=random,recent=recent,arms={},shortest=None,
             overlength=sum(n>128 for a in lens for n in a))
    def evaluate(weights):
        order=[sorted(range(8),key=lambda j:(not lens[i][j],w[j] if w[j] is not None else math.inf))
               for i,w in enumerate(weights)]
        stats,ev=summarize(order,recs,base)
        if ev[-1]!=events[-1]:
            raise ValueError('saturation drift')
        for k in range(3):
            a,b=ev[k],events[k]
            stats[k].update(gained=len(a-b),lost=len(b-a),interval=interval(sites,a,b),
                            extra_interval=interval(sites,a-base,b-base))
        return stats
    out['shortest']=evaluate(lens)
    for seed in SEEDS:
        for size in SIZES:
            for mode in MODES:
                if blocked():
                    raise SystemExit('stopped')
                run=model_name(seed,size,mode)
                tag=f'{label}-{seed}-{size}-{mode}'
                rec=read(OUT/(tag+'.json'))
                h=sha((ROOT/run/'last.pt').read_bytes())
                v=rec['values']
                if (rec['key']!=digest(tag,run,h,sha((ROOT/'alphabet.json').read_bytes()),info) or
                    rec['run']!=run or len(v)!=len(lens) or
                    any((x is not None)!=(0<n<=128) for a,b in zip(lens,v,strict=True)
                        for n,x in zip(a,b,strict=True))):
                    raise ValueError('invalid scoring')
                means=[[x/n if x is not None else None for n,x in zip(a,b)] for a,b in zip(lens,v)]
                out['arms'][tag]=dict(mean=evaluate(means),total=evaluate(v),cpu_s=rec['cpu_s'],wall_s=rec['wall_s'])
    dest=OUT/(label+'-report.json')
    if dest.exists() and read(dest)!=out:
        raise ValueError('summary drift')
    atomic(dest,json.dumps(out))


if __name__=='__main__':
    report(*sys.argv[1:])
