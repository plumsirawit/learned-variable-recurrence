"""E46. Reconstruct decoding input identities independently of the unmodified Lean tasks."""
from collections import Counter
import json
import sys

from .context_draws import OUT,PANELS,SELECTOR,LOCAL,FROZEN,ARMS,support,view,tag,trials
from .control import start,atomic,blocked
from .lean_workers import LeanPool
from .local_audit import check
from .local_retrieval import panel
from .paired_reports import compare
from .premise_groups import OUT as GROUPS,reconstruct
from .restart_decode import read_batches
from .restart_report import winners,matched,score
from .restarts import study,read,digest

SIZES=('pilot','large')


def controls(label,identity):
    old=read(LOCAL/label/'audit-suffix.json')
    wide=read(GROUPS/label/'report.json')
    kern=read(SELECTOR/label/'report.json')
    if any(d['sites']!=identity for d in (old,wide,kern)):
        raise ValueError('control mismatch')
    symbol=set(old['baseline'])
    group=set(wide['arms']['all4']['verified'])
    portfolio=set(old['union'])|group
    if len(portfolio)!=kern['wide']:
        raise ValueError('wrong symbolic portfolio')
    portfolio.update(*(kern['arms'][z+'-full']['wins'] for z in ('apply','simp')))
    return symbol,group,portfolio


def generated(label,size,seed,arm,j,inputs):
    plan=trials(size,seed,j)
    receipt=read(OUT/f'contextdraw-{size}-{seed}-{j}.done')
    if receipt!=[list(v) for v in plan]:
        raise ValueError('sampling incomplete')
    name=tag(label,size,seed,arm,j)
    _,run,base=next(t for t in plan if t[0]==name)
    tasks={k:(int(k),r,p,'') for k,(r,p) in view(name,inputs).items()}
    return read_batches(name,tasks,run,base,OUT)


def verify(label,seed,j,*,inputs_fn=support,arms=ARMS,output=OUT,signature=FROZEN,
           generate=generated,make_tag=tag):
    start()
    rows=panel(label)
    inputs,keys=inputs_fn()
    sig=[digest(r,p) for r,p in rows]
    if sig!=[v['site'] for v in inputs[label]] or [r['goal'] for r,p in rows]!=[v['goal'] for v in inputs[label]]:
        raise ValueError('goal drift')
    identity=digest(sig)
    symbol,group,portfolio=controls(label,identity)
    tasks={k:(int(k),*rows[int(k)],'') for k in keys}
    sites={i:r for i,(r,p) in enumerate(rows)}
    folder=output/label
    jobs={}
    policies={}
    results=dict(identity=identity,inputs=signature,seed=seed,j=j,base=len(symbol),portfolio=len(portfolio),
                 group=score_group(label),arms={},pairs={})
    for size in SIZES:
        for arm in arms:
            if blocked():
                raise SystemExit('paused')
            key=f'{size}-{arm}'
            name=make_tag(label,size,seed,arm,j)
            acts,gen=generate(label,size,seed,arm,j,inputs)
            if not (folder/(name+'.json')).exists():
                study(name,tasks,acts,folder,panels=[identity])
            p=policies[key]=reconstruct(folder,name,acts,tasks,identity,jobs)
            w=winners(p)
            results['arms'][key]=dict(score(p,symbol),generation=gen,wins=sorted(w),extra_portfolio=len(w-portfolio),
                vs_group=compare(sites,w,group),reasons=read(folder/(name+'.json'))['counts'])
    (folder/'suffix').mkdir(exist_ok=True)
    with LeanPool(max_workers=5) as pool:
        check_results=Counter(dict(pool.map(lambda item:check(folder,item),jobs.items())).values())
    if len(jobs)!=check_results['verified']:
        raise ValueError('suffix disagreement')
    results['suffix']=check_results
    left,right=arms
    for x,y in [(s+'-'+right,s+'-'+left) for s in SIZES]+[('large-'+m,'pilot-'+m) for m in (right,left)]:
        a,b=policies[x],policies[y]
        results['pairs'][x+' vs '+y]=dict(first=compare(sites,winners(a,1),winners(b,1)),
            slots=compare(sites,winners(a),winners(b)),calls=matched(a,b,sites,symbol),
            outside=compare(sites,winners(a)-portfolio,winners(b)-portfolio))
    print(label,seed,j,check_results,{k:v['prefix'] for k,v in results['arms'].items()})
    atomic(folder/f'report-{seed}-{j}.json',json.dumps(results,indent=2))


def score_group(label):
    return {k:v for k,v in read(GROUPS/label/'report.json')['arms']['all4'].items() if k!='verified'}


if __name__=='__main__':
    verify(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
