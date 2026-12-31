"""E47. Cost replay through first acceptance, with independently validated scripts."""
from collections import Counter
import json

from .context_check import controls
from .control import atomic,start,blocked
from .paired_reports import compare
from .restarts import digest,read
from .search_tree import ARMS,SEEDS,cohort,tag,PANELS,OUT,request


def validate(s,r,p,*,directory=None):
    reachable={r['goal']:[]}
    closed=False
    for j,node in enumerate(s['history']):
        if closed or j>=3 or reachable.get(node['goal'])!=node['path'] or len(node['calls'])>(6 if j==0 else 4):
            raise ValueError('invalid path')
        for c in node['calls']:
            path=node['path']+[c['tac']]
            key=request(r,p,path)[0]
            base=OUT if directory is None else directory(key)
            rec=read(base/'checks'/(key+'.json'))
            if closed or key!=c['key'] or key!=rec['key'] or rec['seconds']!=c['seconds']:
                raise ValueError('wrong call')
            why=rec['why']
            if why=='open':
                g=rec['goal']
                if g in reachable:
                    why='duplicate'
                else:
                    reachable[g]=path
            if (why!=c['why'] or len(rec['audits'])!=c['audit_n'] or
                sum(a['seconds'] for a in rec['audits'])!=c['audit_s']):
                raise ValueError('invalid cost')
            closed=why=='verified'
            if closed and (c['audit_n']!=2 or any(x['why']!='verified' for x in rec['audits'])):
                raise ValueError('invalid proof')
    if closed!=s['won'] or list(reachable)!=s['seen']:
        raise ValueError('inconsistent search')


def replay(seeds):
    cost=Counter()
    for i,state in enumerate(seeds):
        for j,node in enumerate(state['history']):
            cost['nodes']+=1
            cost['tokens']+=node.get('tokens',0)
            cost['positions']+=node.get('positions',0)
            cost['work']+=node.get('positions',0)*node.get('params',0)
            cost['generation']+=node.get('gen_s',0.)
            cost['elapsed']+=node.get('gen_s',0.)+node.get('context_s',0.)+node['retrieve_s']
            for c in node['calls']:
                cost[c['why']]+=1
                cost['calls']+=1
                cost['audit']+=c['audit_n']
                cost['total']+=1+c['audit_n']
                cost['elapsed']+=c['seconds']+c['audit_s']
                cost['neural']+=c['src']=='n'
                if c['why']=='verified':
                    cost['restart']=int(i!=0)
                    cost['depth']=1+len(node['path'])
                    cost['feedback']=int(bool(node['path']))
                    cost['resampled_root']=int(j==0 and i!=0)
                    cost['neural_close']=int(c['src']=='n')
                    return cost
    return cost


CAPS={'calls':[4,8,14,28],'total':[6,10,16,30],'elapsed':[15,30,60,120],
      'tokens':[256,512,1024,2048],'nodes':[1,2,3,6],'work':[10**11,2*10**11,4*10**11,8*10**11]}


def summary(metrics,sites,base,portfolio):
    wins={k for k,z in metrics.items() if z['verified']}
    total=Counter()
    for z in metrics.values():
        total.update(z)
    result=dict(n=len(sites),wins=sorted(wins),count=len(wins),total=total,
                extra=len(wins-base),extra_wide=len(wins-portfolio),
                progress=sum(z['open']>0 for z in metrics.values()),
                late_extra=sum(metrics[k]['feedback'] for k in wins-portfolio))
    return result


def report():
    start()
    rows=cohort()
    sig=digest([digest(k,r,p) for k,(r,p) in rows.items()])
    base=set()
    portfolio=set()
    for label in PANELS:
        b,_,wide=controls(label,digest([digest(r,p) for k,(r,p) in rows.items() if k.startswith(label+'-')]))
        base.update(f'{label}-{i}' for i in b)
        portfolio.update(f'{label}-{i}' for i in wide)
    data=dict(sites=sig,base=len(base),portfolio=len(portfolio),arms={},contrasts={},caps=CAPS)
    for arm in ARMS:
        states=[]
        for seed in SEEDS:
            t=tag(arm,seed,2)
            result=read(OUT/(t+'.json'))
            if result['tag']!=t or result['sites']!=sig or list(result['states'])!=list(rows):
                raise ValueError('incomplete search')
            states.append(result['states'])
            for k,(r,p) in rows.items():
                if blocked():
                    raise SystemExit('paused')
                validate(states[-1][k],r,p)
        sites={k:r for k,(r,p) in rows.items()}
        both={k:replay([s[k] for s in states]) for k in sites}
        agg=data['arms'][arm]=summary(both,sites,base,portfolio)
        agg['seeds']=[summary({k:replay([s[k]]) for k in sites},sites,base,portfolio) for s in states]
        agg['panels']={l:summary({k:v for k,v in both.items() if k.startswith(l+'-')},
                        [k for k in sites if k.startswith(l+'-')],base,portfolio) for l in PANELS}
        agg['curves']={f'{m}-{cap}':sorted(k for k,z in both.items() if z['verified'] and z[m]<=cap)
                       for m,caps in CAPS.items() for cap in caps}
        print(arm,agg['count'],agg['extra_wide'],agg['total'],flush=True)
    for a,b in [('large','pilot'),('large','symbol'),('pilot','symbol')]:
        item=data['contrasts'][a+' vs '+b]={}
        u,v=(data['arms'][x] for x in (a,b))
        left,right=set(u['wins']),set(v['wins'])
        item['full']=compare(sites,left,right)
        item['outside']=compare(sites,left-portfolio,right-portfolio)
        item['by_seed']=[compare(sites,set(x['wins']),set(y['wins'])) for x,y in zip(u['seeds'],v['seeds'],strict=True)]
        for k in u['curves']:
            x,y=set(u['curves'][k]),set(v['curves'][k])
            item[k]=dict(n=[len(x),len(y)],**compare(sites,x,y))
    atomic(OUT/'report.json',json.dumps(data,indent=2))


if __name__=='__main__':
    report()
