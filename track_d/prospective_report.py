"""Summarize E27 in paired theorem units. Each seed has its own file bootstrap."""
from collections import Counter
import json
import sys

from .capacity_panel import FIXED
from .capacity_report import read, phase, extract, summarize
from .control import start, blocked
from .data import sha
from .progress_report import support
from .prospective import OUT, SEEDS, choose
from .replication_report import interval
from .transition import CACHE, mentions


def proof(x):
    if not x['verified']:
        return False
    if not all(x[k]['why']=='verified' for k in ('first','again')):
        raise ValueError('replay failure')
    return True


def results(rows,arg,keys,baseline=None):
    tag='prospective-'+arg
    stats,records=phase(tag)
    meta=read(OUT/(arg+'.json'))
    slates=[{k:rec['checks'][v]['tac'] for k,v in rec['slots'].items()} for rec in records]
    if (sha(json.dumps(slates).encode())!=meta['slates'] or
        any(set(s)!=set(keys) or any(mentions(r['decl'],t) for t in s.values())
            for (r,p),s in zip(rows,slates,strict=True))):
        raise ValueError('changed slate')
    audits=read(CACHE/(tag+'.json'))
    out=dict(removed=meta['removed'],arms={},cpu=stats['cpu_s'],wall=stats['wall_s'],
             probes=Counter(r['probe']['status'] for r in records))
    events={}
    for key in keys:
        raw,_=summarize(extract(records,key))
        counts,e=support(records,key,audits)
        if baseline is not None:
            e['new']=e['combined']-baseline
            e['new_direct']=e['direct']-baseline
        events[key]=e
        out['arms'][key]=dict(raw=raw,audit=counts,counts={k:len(v) for k,v in e.items()})
    return out,events


def report(groups):
    rows=choose(quiet=True)
    sites=dict(enumerate(read(OUT/'sites.json')))
    controls,c=results(rows,'controls',FIXED)
    skip_checks=[read(OUT/f'finisher/{i}.json') for i in sites]
    skip={i for i,x in enumerate(skip_checks) if proof(x)}
    baseline=skip.union(*(e['combined'] for e in c.values()))
    out=dict(controls=controls,skip=len(skip),union=len(baseline),
             finish=Counter(x['first']['why'] for x in skip_checks),students={})
    for group in groups:
        if group not in ('selected','joint','kernel','long'):
            raise ValueError('unknown group')
        sizes=('pilot','large')
        recipes={'selected':['T','C'],'joint':['repeat','narrow','broad'],
                 'kernel':['fixed','expanded'],'long':['long']}[group]
        if group=='long':
            sizes=('pilot',)
        keys=[s+'-'+r for s in sizes for r in recipes]
        for seed in SEEDS:
            arg=group+'-'+str(seed)
            info,events=results(rows,arg,keys,baseline)
            pairs=[(s+'-'+recipes[-1],s+'-'+r) for s in sizes for r in recipes[:-1]]
            if len(sizes)==2:
                pairs.extend(('large-'+r,'pilot-'+r) for r in recipes)
            if group in ('kernel','long'):
                prior_keys=[s+'-'+r for s in ('pilot','large') for r in ('repeat','narrow','broad')]
                _,prior=results(rows,'joint-'+str(seed),prior_keys,baseline)
                events.update(prior)
                if group=='kernel':
                    pairs.extend((s+'-'+r,s+'-broad') for s in sizes for r in recipes)
                else:
                    pairs.extend(('pilot-long',s+'-broad') for s in ('pilot','large'))
            effects={}
            for x,y in pairs:
                if blocked():
                    raise SystemExit('paused')
                diffs={}
                for k,a in events[x].items():
                    b=events[y][k]
                    diffs[k]=dict(delta=len(a)-len(b),wins=len(a-b),losses=len(b-a),
                                  interval_pp=interval(sites,a,b))
                effects[x+' vs '+y]=diffs
            info['effects']=effects
            out['students'][arg]=info
    return out


if __name__=='__main__':
    start()
    print(json.dumps(report(sys.argv[1:]),indent=2))
