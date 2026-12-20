"""E59a. Direct E53 dense-boundary measurements on main development roots."""
import json
import sys
import torch
from .action_support import controls
from .capacity_report import phase,general,extract,summarize
from .control import ROOT,start,atomic,blocked
from .cpu_decode import launch
from .data import sha
from .joint_eval import support
from .long_fit import OUT,PARAMS,ARMS,DIGEST,SCHEDULE,name,inputs,check,load
from .paired_reports import compare
from .progress_report import support as events
from .recipe_data import OUT as REC
from .recipe_eval import evaluate
from .transition import CACHE,audit,mentions


def boundary(size,seed,mode,meta):
    run=name(size,seed,mode)
    if (OUT/(run+'.done')).read_text()!=DIGEST[seed]:
        raise ValueError('no fit receipt')
    final=check(size,seed,mode,meta)
    p=ROOT/(run+'-stage1')/'last.pt'
    d=torch.load(p,map_location='cpu',weights_only=True)
    b=SCHEDULE[0]
    if (d['spec']['steps']!=b or d['stats']['step']!=b or d['stats']['contended'] or
        any(v!=final[k] for k,v in d['spec'].items() if k!='steps') or
        any(d['stats'][z]!=[r for r in final[z] if r['step']<=b] for z in ('records','probes')) or
        d['stats']['positions']!=16384*b or d['stats']['targets']!=16384*b):
        raise ValueError('stage mismatch')
    return sha(p.read_bytes())


def measure(tag,run,base,rows):
    _,recs=phase(tag)
    audits=load(CACHE/(tag+'.json'))
    counts,e=events(recs,run,audits)
    acts=extract(recs,run)
    raw,_=summarize(acts)
    e['strict']={i for i in e['combined'] if not mentions(rows[i][0]['decl'],acts[i]['tac'])}
    e['strict_new']=e['strict']-base
    return dict(raw=raw,audit=counts,strict=len(e['strict']),strict_new=len(e['strict_new']),metrics=general(run)),e


def study(size,seed):
    start()
    if size not in PARAMS:
        raise ValueError('unknown size')
    tag=f'densecheck-{size}-{seed}'
    final=f'longfit-{size}-{seed}'
    if (OUT/(final+'.eval')).read_text()!=DIGEST[seed]:
        raise ValueError('missing final')
    meta,data=inputs(seed,'cpu')
    runs={m:name(size,seed,m) for m in ARMS}
    hashes={m:boundary(size,seed,m,meta) for m in ARMS}
    if not (REC/tag/'whole.json').exists():
        launch([v+'-stage1' for v in runs.values()],'kernel')
        evaluate(tag,runs,meta,data['draws'],early=True,schedule=SCHEDULE)
    del data
    rows=support()
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,rows)
    base=controls('main')
    sites={i:r for i,(r,p) in enumerate(rows)}
    arms,obs={},{}
    for m,v in runs.items():
        if blocked():
            raise SystemExit('paused')
        arms[m],obs[m]=measure(tag,v+'-stage1',base,rows)
        arms[m+'-final'],obs[m+'-final']=measure(final,v,base,rows)
    effects={}
    for a,b in [('broad','compact')]+[(m+'-final',m) for m in ARMS]:
        effects[a+' vs '+b]={k:compare(sites,obs[a][k],obs[b][k])
                             for k in ('applicable','changed','direct','strict','strict_new')}
    output=dict(hashes=hashes,arms=arms,effects=effects)
    atomic(OUT/(tag+'.json'),json.dumps(output,indent=2))
    print({m:(v['strict'],v['strict_new'],v['audit']['applicable']) for m,v in arms.items()})


if __name__=='__main__':
    study(sys.argv[1],int(sys.argv[2]))
