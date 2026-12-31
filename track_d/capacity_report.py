"""Read-only aggregation of E14 from all root records. CPU output only."""
from collections import Counter
import json
from .capacity import OUT, check_run, name
from .capacity_panel import PANEL,FIXED
from .capacity_metrics import names
from .control import start,atomic
from .metrics import paired
from .replication_report import interval


def read(path):
    return json.loads(path.read_text())


def phase(tag):
    folder=PANEL/tag
    data=read(folder/'summary.json')
    if data['n']!=512:
        raise ValueError('wrong panel size')
    records=[read(folder/f'{i}.json') for i in range(512)]
    for r in records:
        for a in r['checks']:
            for k in ('direct','post'):
                check=a.get(k)
                if check and check['verified'] and (check['first']['why']!='verified' or
                        check['again']['why']!='verified'):
                    raise ValueError('missing cold replay')
    return data,records


def ratio(a,b):
    return a/b if b else None


def extract(records,key):
    return [r['checks'][r['slots'][key]] for r in records]


def summarize(actions):
    states=[a['diagnostic']['status'] for a in actions]
    direct={i for i,a in enumerate(actions) if a.get('direct',{}).get('verified')}
    follow={i for i,a in enumerate(actions) if a.get('post',{}).get('verified')}
    if direct&follow:
        raise ValueError('postlude called after closure')
    parsed={i for i,s in enumerate(states) if s in ('parsed_only','changed','closed','unchanged','error','admission')}
    applicable={i for i,s in enumerate(states) if s in ('changed','unchanged','closed')}
    changed={i for i,s in enumerate(states) if s=='changed'}
    info=dict(states=Counter(states),nonempty=sum(bool(a['tac']) for a in actions),
              permitted=sum(a['permitted'] for a in actions),
              parsed=len(parsed),applicable=len(applicable),changed=len(changed),
              direct=len(direct),post=len(follow),combined=len(direct|follow),
              progress=len(changed|direct),diff_closed_vs_direct=len(
                  {i for i,s in enumerate(states) if s=='closed'}^direct),
              direct_status=Counter(a['direct']['first']['why'] for a in actions if 'direct' in a),
              post_status=Counter(a['post']['first']['why'] for a in actions if 'post' in a),
              instrument_tactic_s=sum(a['diagnostic'].get('ns',0) for a in actions)/1e9,
              checks_s=sum(a.get(k,{}).get('seconds',0.) for a in actions for k in ('direct','post')))
    return info,dict(direct=direct,combined=direct|follow,changed=changed,applicable=applicable,
                     parsed=parsed,progress=changed|direct)


def general(run):
    metrics=read(OUT/f'{run}-metrics.json')['summary']
    m=metrics['ids']
    for suffix in ('','_visible','_unseen'):
        metrics['precision'+suffix]=ratio(m.get('hit'+suffix,0),m.get('pred'+suffix,0))
        metrics['recall'+suffix]=ratio(m.get('hit'+suffix,0),m.get('true'+suffix,0))
    return metrics


def aggregate(phases):
    alternate={'alternate','alternate-pair'}
    if alternate.intersection(phases) and set(phases)-alternate:
        raise ValueError('report alternate rates separately')
    sites=dict(enumerate(read(PANEL/'sites.json')))
    base,records=phase('controls')
    controls={}
    supports={}
    for k in FIXED:
        controls[k],supports[k]=summarize(extract(records,k))
    auto=supports['aesop']['direct']|supports['grind']['direct']
    fixed=set.union(*(d['direct'] for d in supports.values()))
    full=set.union(*(d['combined'] for d in supports.values()))
    output=dict(controls=controls,auto=len(auto),fixed=len(fixed),full=len(full),
                control_total=base,files=len({r['file'] for r in sites.values()}),results={},pairs={})
    arms={}
    for tag in phases:
        work,records=phase(tag)
        output[tag+'_total']=work
        for arm,seed,rate in names(tag):
            run=name(arm,seed,rate)
            train=check_run(arm,seed,rate)
            fields,events=summarize(extract(records,run))
            if fields['direct']!=work['summary'][run]['direct']:
                raise ValueError('count mismatch')
            arms[arm,seed]=events
            extra=events['combined']-full
            metrics=general(run)
            report=dict(measurements=fields,metrics=metrics,
                        direct_new_vs_auto=len(events['direct']-auto),
                        direct_new_vs_fixed=len(events['direct']-fixed),
                        combined_new_vs_full=len(extra),combined_with_full=len(events['combined']|full),
                        combined_vs_name1=paired(events['combined'],supports['name1']['combined']),
                        seconds_per_extra=ratio(fields['checks_s']+metrics['decode_s'],len(extra)),
                        padded_6ND=6*train['params']*train['positions'],
                        nonpad_per_s=train['nonpad']/train['wall_s'],
                        train={k:train[k] for k in ('step','lr','positions','nonpad','targets','wall_s',
                              'cpu_s','peak_bytes','attention_cells')})
            output['results'][run]=report
    for seed in (17,29):
        for a,b in [('large','reference'),('compute','reference'),('large','compute'),
                    ('more-large','large'),('more-reference','reference'),('more-large','more-reference'),
                    ('v1-large','v1-reference'),('large','v1-large'),('reference','v1-reference')]:
            if (a,seed) not in arms or (b,seed) not in arms:
                continue
            comparisons={}
            for k in ('direct','combined','applicable','progress','parsed','additional'):
                if k=='additional':
                    x,y=arms[a,seed]['combined']-full,arms[b,seed]['combined']-full
                else:
                    x,y=arms[a,seed][k],arms[b,seed][k]
                comparisons[k]=dict(paired(x,y),delta=len(x)-len(y),file_interval_pp=interval(sites,x,y))
            output['pairs'][f'{a}-{b}-{seed}']=comparisons
    return output


if __name__=='__main__':
    import sys
    start()
    print(json.dumps(aggregate(sys.argv[1:]),indent=2))
