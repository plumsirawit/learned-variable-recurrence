"""Paired E21b at the transferred and tuned peaks, keeping reused controls immutable."""
import json
from .capacity_panel import PANEL, FIXED, roots
from .capacity_report import phase, extract, read, summarize, general
from .control import start, atomic
from .data import sha
from .density_fit import inputs
from .pretrain import selection, name as reference
from .pretrain_eval import plans
from .progress_report import support
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .recipe_report import trajectory
from .replication_report import interval
from .transition import CACHE, audit, mentions
from .transfer import OUT, check, name, decision


def scores(tag,run,expanded,decls,schedule=None):
    _,records=phase(tag)
    audits=read(CACHE/(tag+'.json'))
    counts,e=support(records,run,audits)
    actions=extract(records,run)
    raw,_=summarize(actions)
    e['novel']=e['combined']-expanded
    e['strict']={i for i in e['combined'] if not mentions(decls[i],actions[i]['tac'])}
    e['strict_new']=e['strict']-expanded
    train=trajectory(run) if schedule is None else trajectory(run,schedule)
    return dict(raw=raw,audit=counts,novel=len(e['novel']),strict=len(e['strict']),
                strict_new=len(e['strict_new']),metrics=general(run),train=train),e


def main():
    start()
    choice=decision()
    if read(OUT/'selection.json')!=choice:
        raise ValueError('changed decision')
    ref=selection()['chosen']
    rows=roots()
    if read(PANEL/'sites.json')!=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()))
                                 for r,p in rows]:
        raise ValueError('site drift')
    decls=[r['decl'] for r,p in rows]
    sites=dict(enumerate(read(PANEL/'sites.json')))
    _,controls=phase('controls')
    expanded=set.union(*(summarize(extract(controls,k))[1]['combined'] for k in FIXED))
    expanded.update(read(PANEL/'finisher/summary.json')['solved'])
    results={}
    for seed in ((17,29,41) if choice['confirm'] else (17,)):
        tag=f'transfer-{seed}'
        meta,bundle=inputs(seed,'cpu')
        rates=sorted({choice['rate'],choice['base']}) if seed==17 else [choice['rate']]
        for r in rates:
            check(seed,r,meta)
        runs={str(r):name(seed,r) for r in rates}
        if not (REC/tag/'whole.json').exists():
            evaluate(tag,runs,meta,{a:bundle['draws']['C'] for a in runs})
        del bundle
        if not (CACHE/(tag+'.json')).exists():
            audit(tag,rows)
        base,spec=plans(seed,ref)['large','C']
        stats,events=scores(base,reference(*spec),expanded,decls)
        result={'standard':stats}
        for rate in rates:
            arm,e=scores(tag,name(seed,rate),expanded,decls)
            arm['diff']={}
            for metric in ('combined','strict','applicable','changed','direct','novel'):
                a,b=e[metric],events[metric]
                arm['diff'][metric]=dict(delta=len(a)-len(b),gained=len(a-b),lost=len(b-a),
                                        interval_pp=interval(sites,a,b))
            result[str(rate)]=arm
        results[seed]=result
        print(seed,[(k,v['strict'],v['novel']) for k,v in result.items()],flush=True)
    atomic(OUT/'results.json',json.dumps(dict(choice=choice,results=results),indent=2))


if __name__=='__main__':
    main()
