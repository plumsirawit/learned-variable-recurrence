"""E47 follow-up. Path provenance and total-budget prefix sensitivity."""
import json
from .control import start,blocked,atomic
from .search_report import ARMS,SEEDS,OUT,read,replay,tag,digest


def path_sources(states):
    for state in states:
        source={():()}
        for node in state['history']:
            path=tuple(node['path'])
            for x in node['calls']:
                trail=source[path]+(x['src'],)
                if x['why']=='open':
                    source[path+(x['tac'],)]=trail
                if x['why']=='verified':
                    return ''.join(trail)
    return ''


def budget(order,metrics,metric,limit):
    used=0
    won=0
    for k in order:
        m=metrics[k]
        if used+m[metric]>limit:
            break
        used+=m[metric]
        won+=m['verified']
    return won,used


def main():
    start()
    report=read(OUT/'report.json')
    data={}
    analysis={}
    for arm in ARMS:
        states=[read(OUT/(tag(arm,s,2)+'.json'))['states'] for s in SEEDS]
        if blocked():
            raise SystemExit('paused')
        seq={k:[z[k] for z in states] for k in states[0]}
        raw=data[arm]={k:replay(pair) for k,pair in seq.items()}
        sources={k:path_sources(pair) for k,pair in seq.items()}
        wins={k for k,s in sources.items() if s}
        if wins!=set(report['arms'][arm]['wins']):
            raise ValueError('search receipt')
        root={k for k,pair in seq.items() if any(s['won'] and len(s['history'])==1 for s in pair)}
        delta=wins-set(report['arms']['symbol']['wins'])
        analysis[arm]=dict(root=len(root),extra_feedback=len(wins-root),neural=len([k for k in wins if 'n' in sources[k]]),
                            neural_extra=sum('n' in sources[k] for k in delta),
                            pure_symbolic_extra=sum('n' not in sources[k] for k in delta),
                            paths={s:sum(t==s for t in sources.values()) for s in sorted(set(sources.values())) if s})
    orders=[sorted(data['symbol'],key=lambda k:digest('E47-budget',j,k)) for j in range(100)]
    curves={}
    for metric,limits in [('calls',[8000,12000,15890]),('total',[16344]),('elapsed',[30000,50000]),
                          ('tokens',[500000,1083858]),('work',[150e12,300e12])]:
        for limit in limits:
            key=metric+'-'+str(int(limit))
            entry=curves[key]={}
            for arm in ARMS:
                if arm=='symbol' and metric in ('tokens','work'):
                    continue
                rows=[budget(o,data[arm],metric,limit) for o in orders]
                entry[arm]=dict(mean=sum(w for w,v in rows)/len(rows),mean_used=sum(v for w,v in rows)/len(rows))
    result=dict(paths=analysis,budgets=curves)
    print(analysis)
    for k,v in curves.items():
        print(k,{a:round(r['mean'],2) for a,r in v.items()})
    atomic(OUT/'costs.json',json.dumps(result,indent=2))


if __name__=='__main__':
    main()
