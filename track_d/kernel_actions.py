"""E43. Measure verified proof yield from dependency ranking, in original source prefixes."""
from collections import Counter
import json
import sys
from .control import start,atomic,blocked
from .data import sha
from .kernel_selector import OUT,candidates,vector,ordering
from .lean_workers import LeanPool
from .local_audit import check
from .local_retrieval import OUT as OLD,panel
from .paired_reports import compare
from .premise_groups import OUT as WIDE,reconstruct
from .restart_report import score,matched,winners,merge
from .restarts import digest,read,study

ARMS=('recent','overlap','name','full')
METHODS=('apply','simp')
TRAINING='07e5bf4e1e1e296dfb1f06fb4766cd25c0e3e203c988295af7a1fbb596394025'


def actions(r,p,models):
    lines=p.splitlines(keepends=True)
    stop=r['decl_line']-1
    if not 0<=stop<len(lines) or not lines[stop].startswith(('theorem '+r['decl'],'lemma '+r['decl'])):
        raise ValueError('boundary')
    entries=list(candidates(''.join(lines[:stop])))
    x=[vector(r['goal'],e,j) for j,e in enumerate(entries)]
    result={}
    for arm in ARMS:
        ns=[entries[j][0] for j in ordering(x,arm,models)[:8]]
        result['apply-'+arm]=(['apply '+n for n in ns]+['']*8)[:8]
        result['simp-'+arm]=(['simp ['+n+']' for n in ns]+['']*8)[:8]
    return result


def prepared(key):
    raw=(OUT/'training.json').read_bytes()
    if sha(raw)!=TRAINING:
        raise ValueError('unapproved selector')
    models=json.loads(raw)['models']
    rows=panel(key)
    identity=digest([digest(r,p) for r,p in rows])
    earlier=read(OLD/key/'audit-suffix.json')
    wide=read(WIDE/key/'report.json')
    if identity!=earlier['sites'] or identity!=wide['sites']:
        raise ValueError('panel drift')
    props={}
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('paused')
        for tag,acts in actions(r,p,models).items():
            props.setdefault(tag,{})[str(i)]=acts
    return rows,identity,earlier,wide,props


def run(key):
    start()
    rows,identity,earlier,wide,props=prepared(key)
    tasks={str(i):(i,r,p,'') for i,(r,p) in enumerate(rows)}
    sites={i:r for i,(r,p) in enumerate(rows)}
    base=set(earlier['baseline'])
    union=set(earlier['union'])
    broad=union|set(wide['arms']['all4']['verified'])
    folder=OUT/key
    policies={}
    jobs={}
    for tag,acts in props.items():
        if not (folder/(tag+'.json')).exists():
            study(tag,tasks,acts,folder,panels=[identity])
        policies[tag]=reconstruct(folder,tag,acts,tasks,identity,jobs)
    (folder/'suffix').mkdir(exist_ok=True)
    with LeanPool(max_workers=5) as pool:
        checks=Counter(dict(pool.map(lambda item:check(folder,item),jobs.items())).values())
    if checks['verified']!=len(jobs):
        raise ValueError('suffix discrepancy')
    report=dict(sites=identity,training=TRAINING,actions=digest(props),base=len(base),union=len(union),
                wide=len(broad),suffix=checks,arms={},pairs={})
    for arm in ARMS:
        policies['mix-'+arm]=merge(*(policies[k+'-'+arm] for k in METHODS))
    for tag,pol in policies.items():
        result=report['arms'][tag]=dict(score(pol,base),beyond=len(winners(pol)-union),
            novel=len(winners(pol)-broad),extra1=len(winners(pol,1)-base),wins=sorted(winners(pol)))
        if tag in props:
            result['counts']=read(folder/(tag+'.json'))['counts']
        method,arm=tag.split('-')
        if arm=='full':
            for ref in ('recent','overlap','name'):
                other=policies[method+'-'+ref]
                report['pairs'][tag+' vs '+ref]=dict(first=compare(sites,winners(pol,1),winners(other,1)),
                    all=compare(sites,winners(pol),winners(other)),matched=matched(pol,other,sites,base))
    atomic(folder/'report.json',json.dumps(report,indent=2))
    print(key,checks,{k:v['prefix'] for k,v in report['arms'].items()})


if __name__=='__main__':
    run(sys.argv[1])
