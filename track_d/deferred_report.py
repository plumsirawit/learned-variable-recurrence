"""E57. Cold proof, deployment, and paired width-by-variety comparisons."""
from collections import Counter
import json
from .control import start,atomic,blocked
from .context_check import controls
from .deferred_draw import spec,samples,validate as model
from .deferred_tree import OUT,OLD,cohort,common,initial_states,folder,tag,read,digest
from .paired_reports import compare
from .search_costs import path_sources,budget
from .search_report import SEEDS,PANELS,validate,replay,CAPS,summary

ARMS=('symbol','pilot-compact','large-compact','pilot-broad','large-broad')


def checked(arm,seed,rows,sig):
    if arm=='symbol':
        key=tag(arm,seed,2)
        z=read(OLD/(key+'.json'))
        if z['tag']!=key or z['sites']!=sig or list(z['states'])!=list(rows):
            raise ValueError('symbol drift')
        states=z['states']
    else:
        size,mode=arm.split('-')
        model(size,seed,mode)
        states,_=initial_states(rows,seed,sig)
        for wave in range(3):
            key=spec(size,seed,mode,wave)[0]
            z=read(OUT/(key+'.json'))
            if z['tag']!=key or z['sites']!=sig or list(z['states'])!=list(rows):
                raise ValueError('incomplete study')
            draws=samples(size,seed,mode,wave,states)
            for k,x in z['states'].items():
                prev=states[k]
                if k not in draws:
                    if x!=prev:
                        raise ValueError('inactive state changed')
                    continue
                h=x['history']
                if (len(h)!=wave+1 or h[:-1]!=prev['history'] or
                    any(h[-1][i]!=v for i,v in draws[k].items()) or
                    h[-1]['path']!=prev['frontier'][0][2] or h[-1]['goal']!=prev['frontier'][0][3]):
                    raise ValueError('search drift')
            states=z['states']
    for k,(r,p) in rows.items():
        if blocked():
            raise SystemExit('paused')
        validate(states[k],r,p,directory=folder)
    return states


def combined(states,sites,base,portfolio):
    seq={k:[s[k] for s in states] for k in sites}
    raw={k:replay(v) for k,v in seq.items()}
    src={k:path_sources(v) for k,v in seq.items()}
    wins={k for k,v in src.items() if v}
    root={k for k,v in seq.items() if any(s['won'] and len(s['history'])==1 for s in v)}
    if wins!={k for k,v in raw.items() if v['verified']}:
        raise ValueError('attribution drift')
    agg=summary(raw,sites,base,portfolio)
    agg['seeds']=[summary({k:replay([s[k]]) for k in sites},sites,base,portfolio) for s in states]
    agg['panels']={p:sum(k.startswith(p+'-') for k in wins) for p in PANELS}
    agg['openings']=sorted(root)
    agg['paths']=Counter(src[k] for k in wins)
    agg['neural']=sum('n' in src[k] for k in wins)
    agg['dispatched']=sum('slate' in h for i,group in enumerate(states) for k,v in group.items()
                          if i==0 or not states[0][k]['won'] for h in v['history'])
    agg['curves']={f'{m}-{limit}':sum(z['verified'] and z[m]<=limit for z in raw.values())
                   for m,limits in CAPS.items() for limit in limits}
    return agg,raw


def totals(raw,sites):
    orders=[sorted(sites,key=lambda k:digest('E47-budget',i,k)) for i in range(100)]
    limits=dict(calls=[8000,12000,15890],total=[16344],elapsed=[30000,50000],
                tokens=[500000,1083858],work=[150e12,300e12])
    out={}
    for key,caps in limits.items():
        if blocked():
            raise SystemExit('paused')
        for limit in caps:
            vals=out[f'{key}-{int(limit)}']={}
            for arm,d in raw.items():
                if arm=='symbol' and key in ('tokens','work'):
                    continue
                runs=[budget(order,d,key,limit) for order in orders]
                vals[arm]=dict(mean=sum(n for n,v in runs)/len(runs),mean_used=sum(v for n,v in runs)/len(runs))
    return out


def main():
    start()
    rows=cohort()
    sites={k:r for k,(r,p) in rows.items()}
    sig=common(rows)
    base=set()
    portfolio=set()
    for label in PANELS:
        b,_,wide=controls(label,digest([digest(r,p) for k,(r,p) in rows.items() if k.startswith(label+'-')]))
        base.update(f'{label}-{i}' for i in b)
        portfolio.update(f'{label}-{i}' for i in wide)
    arms={}
    raw={}
    for arm in ARMS:
        states=[checked(arm,seed,rows,sig) for seed in SEEDS]
        a,raw[arm]=combined(states,sites,base,portfolio)
        arms[arm]=a
        print(arm,a['count'],a['dispatched'],a['total'],flush=True)
    if arms['symbol']['wins']!=read(OLD/'report.json')['arms']['symbol']['wins']:
        raise ValueError('symbolic control drift')
    tests={}
    pairs=[(a,'symbol') for a in ARMS[1:]]
    pairs.extend(('large-'+m,'pilot-'+m) for m in ('compact','broad'))
    pairs.extend((s+'-broad',s+'-compact') for s in ('pilot','large'))
    for a,b in pairs:
        u,v=arms[a],arms[b]
        x,y=set(u['wins']),set(v['wins'])
        tests[a+' vs '+b]=dict(strict=compare(sites,x,y),outside=compare(sites,x-portfolio,y-portfolio),
            opening=compare(sites,set(u['openings']),set(v['openings'])),
            by_seed=[compare(sites,set(l['wins']),set(r['wins'])) for l,r in zip(u['seeds'],v['seeds'],strict=True)])
    result=dict(sites=sig,base=len(base),portfolio=len(portfolio),arms=arms,tests=tests,aggregate=totals(raw,sites))
    atomic(OUT/'report.json',json.dumps(result,indent=2))


if __name__=='__main__':
    main()
