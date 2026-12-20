"""E37. Join fixed CPU/GPU orders with checked proof receipts after the full grid."""
from collections import Counter
import csv
import json
import sys

from .chars import read as alphabet
from .control import ROOT,atomic,start,blocked
from .data import sha
from .lexical_rank import order as lexical
from .local_retrieval import panel,OUT as LOCAL
from .policy_data import OUT,SEEDS,MODES,load
from .policy_fit import parent,key
from .policy_panel import prepare,OUT as FRESH
from .policy_score import PANELS,order,SLATE_SHA
from .prefix_report import summarize
from .restarts import digest,read
from .replication_report import interval

SIZES=('pilot','large')
ARMS=('base',*MODES)


def inputs():
    meta=load(OUT/'data.json')
    policies={}
    for seed in SEEDS:
        for size in SIZES:
            done=read(OUT/f'rescore-{size}-{seed}.done')
            base,h=parent(seed,size)
            for arm in ARMS:
                run=base if arm=='base' else key(size,seed,arm)
                rec=load(OUT/f'scores-{size}-{seed}-{arm}.json',done[arm])
                checkpoint=sha((ROOT/run/'last.pt').read_bytes())
                if (rec['run']!=run or rec['arm']!=arm or rec['checkpoint']!=checkpoint or
                    rec['tag']!=digest(run,arm,h,checkpoint,SLATE_SHA,meta['sha256'])):
                    raise ValueError('checkpoint mismatch')
                if arm!='base':
                    stats=read(ROOT/run/'summary.json')
                    if stats['step']!=512 or stats['contended'] or stats['initial']!=h:
                        raise ValueError('fit mismatch')
                policies[f'{size}-{seed}-{arm}']=rec
    return policies


def outcomes(path,slots,counts):
    series=[]
    for i in range(len(slots)):
        checks=[]
        for s in slots[str(i)]:
            if s is None:
                counts['empty']+=1
                checks.append(None)
                continue
            rec=read(path/'checks'/(s+'.json'))
            if rec['key']!=s:
                raise ValueError('check drift')
            status=rec['first']['why']
            if status=='verified':
                if rec['again']['why']!='verified':
                    status='replay_failed'
                elif read(path/'suffix'/(s+'.json'))['result']['why']!='verified':
                    status='suffix_failed'
            counts[status]+=1
            checks.append((status=='verified',rec['first']['seconds']+(rec['again'] or {}).get('seconds',0)))
        if len(checks)!=8:
            raise ValueError('missing slot')
        series.append(checks)
    return series


def references(p,rows,items):
    path=FRESH if p=='new' else LOCAL/p
    recent=read(path/'recent.json')
    expected=digest([digest(r,q) for r,q in rows])
    if (expected!=digest([x['site'] for x in items]) or
        recent['actions']!=digest({str(i):r['acts'] for i,r in enumerate(items)})):
        raise ValueError('candidate drift')
    count=Counter()
    if p=='new':
        confirmed=read(path/'confirmed.json')
        ctrl=read(path/'controls.json')
        if (confirmed['sites']!=expected or confirmed['sources']!={'recent':digest(recent),'controls':digest(ctrl)}):
            raise ValueError('sealed check drift')
        controls=outcomes(path,ctrl['slots'],count)
        base={i for i,seq in enumerate(controls) if any(t and t[0] for t in seq)}
    else:
        audit=read(path/'audit-suffix.json')
        if audit['sites']!=expected:
            raise ValueError('prior panel')
        base=set(audit['baseline'])
    counts=Counter()
    recs=outcomes(path,recent['slots'],counts)
    return base,recs,counts,count


def contrast(sites,a,b,base):
    diffs=dict(delta=len(a)-len(b),wins=len(a-b),losses=len(b-a),interval=interval(sites,a,b))
    a,b=a-base,b-base
    diffs.update(extra=len(a)-len(b),extra_interval=interval(sites,a,b))
    return diffs


def report(p,inputs,policies):
    info=inputs[p]['info']
    rows=prepare()[0] if p=='new' else panel(p)
    sites={i:r for i,(r,q) in enumerate(rows)}
    base,recs,counts,control=references(p,rows,info)
    alpha=alphabet()
    orders={'recent':[list(range(8)) for r in rows],'shortest':[],'exact':[],'pieces':[]}
    for (r,q),item in zip(rows,info,strict=True):
        if blocked():
            raise SystemExit('paused')
        names,by=lexical(r,q)
        if ([f'simp [{s}]' for s in names]+['']*8)[:8]!=item['acts']:
            raise ValueError('lexical slate')
        for arm in ('exact','pieces'):
            orders[arm].append(by[arm])
        sizes=[len(alpha.encode(t)) if t else float('inf') for t in item['acts']]
        orders['shortest'].append(sorted(range(8),key=lambda j:sizes[j]))
    for tag,v in policies.items():
        orders[tag]=order(info,v['panels'][p]['values'])
    out=dict(n=len(sites),controls=len(base),counts=counts,control_checks=control,curves={},diffs={})
    events={}
    for tag,idx in orders.items():
        curve,w=summarize(idx,recs,base)
        if len(idx)!=len(sites) or any(sorted(ordering)!=list(range(8)) for ordering in idx):
            raise ValueError('not a permutation')
        out['curves'][tag]=curve
        events[tag]=w
        if w[-1]!=events['recent'][-1]:
            raise ValueError('saturation')
    for seed in SEEDS:
        pairs=[]
        for size in SIZES:
            for x,y in [('S','base'),('H','S'),('V','H'),('V','S'),('P','V'),('P','S')]:
                pairs.append((f'{size}-{seed}-{x}',f'{size}-{seed}-{y}'))
            pairs.extend((f'{size}-{seed}-{a}',b) for a in ARMS for b in ('exact','pieces'))
        pairs.extend((f'large-{seed}-{arm}',f'pilot-{seed}-{arm}') for arm in ARMS)
        for x,y in pairs:
            if blocked():
                raise SystemExit('stopped')
            out['diffs'][x+' vs '+y]=contrast(sites,events[x][0],events[y][0],base)
    return out


def table():
    data=read(OUT/'results.json')
    tab=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    tab.writerow('panel policy n controls first second fourth eighth extra1 extra2 extra4 extra8 calls1 calls2 calls4 calls8 early4 lean4_s score_s'.split())
    for p,result in data['panels'].items():
        for tag,curve in result['curves'].items():
            t=data['costs'].get(tag,{}).get(p,{}).get('wall_s')
            tab.writerow([p,tag,result['n'],result['controls'],
                          *[r[k] for k in ('total','extra','calls') for r in curve],
                          curve[2]['early'],round(curve[2]['seconds'],3),round(t,4) if t is not None else '-'])


if __name__=='__main__':
    start()
    if sys.argv[1:]==['table']:
        table()
    else:
        policies=inputs()
        data=load(OUT/'slates.json',SLATE_SHA)
        costs={k:{p:{field:t for field,t in v.items() if field!='values'} for p,v in row['panels'].items()}
               for k,row in policies.items()}
        result={p:report(p,data,policies) for p in PANELS}
        atomic(OUT/'results.json',json.dumps(dict(costs=costs,panels=result),indent=2))
