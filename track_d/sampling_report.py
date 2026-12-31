"""Aggregate paired capacity slates and equal-slot restart policies."""
from collections import Counter
import json
from .control import start,blocked
from .data import sha
from .paired_reports import compare,read
from .sampling import plans,inputs
from .slate import OUT,POST,CHEAP,NEURAL,support,inputs as e9_inputs


def verify_slate(arm,rows,ids):
    data=read(OUT/arm/'slots.json')
    if arm not in CHEAP:
        actual=(e9_inputs if arm in NEURAL else inputs)(arm,rows,ids)
        if any(data['actions'][str(i)]!=actual[i] for i in ids):
            raise ValueError('wrong proposals')
    events={k:set() for k in (1,2,4,8)}
    for i in ids:
        ctx=sha(json.dumps([*rows[i],POST,32]).encode())
        keys=data['keys'][str(i)]
        if len(keys)!=8:
            raise ValueError('missing slots')
        for j,(key,tac) in enumerate(zip(keys,data['actions'][str(i)],strict=True)):
            if key!=sha(json.dumps([ctx,tac]).encode()):
                raise ValueError('wrong key')
            rec=read(OUT/'checks'/f'{key}.json')
            if rec['key']!=key:
                raise ValueError('wrong script')
            if rec['why']=='verified':
                if rec['first']['why']!='verified' or rec['again']['why']!='verified':
                    raise ValueError('missing verification')
                for k,solved in events.items():
                    if j<k:
                        solved.add(i)
    stats=data['stats']
    if any(v!=set(stats['solved'][str(k)]) for k,v in events.items()):
        raise ValueError('wrong prefix count')
    result=dict(prefix=[len(v) for v in events.values()],unique=stats['unique'],why=stats['why'],
                check_s=stats['check_s']+stats['replay_s'],cpu_s=stats['costs']['cpu_s'])
    if arm not in (*CHEAP,'name8'):
        batches=[read(OUT/arm/f'batch-{i}.json') for i in range(0,len(ids),8)]
        steps=[s for b in batches for g in b['outputs'] for s in g['steps']]
        result.update(gen_s=sum(b['gen_s'] for b in batches),gen_cpu_s=sum(b['cpu_s'] for b in batches),
                      peak_bytes=max(b['peak_bytes'] for b in batches),ends=Counter(s['reason'] for s in steps),
                      tokens=sum(s['tokens'] for s in steps))
    return events,result


def report(complete):
    rows,ids=support()
    sites={i:rows[i][0] for i in ids}
    output={'n':len(ids),'files':len({r['file'] for r in sites.values()}),'arms':{},'pairs':{},'repeat':{}}
    all_events={}
    labels=[*CHEAP,'name8','char-T','char-J','wide-T','wide-J']
    plan=list(plans())
    if complete:
        labels.extend(a for a,ckpt,seed in plan if a not in labels)
    for arm in labels:
        if blocked():
            raise SystemExit('paused')
        all_events[arm],output['arms'][arm]=verify_slate(arm,rows,ids)
    base=set.union(*(all_events[a][8] for a in (*CHEAP,'name8')))
    output['base']=len(base)
    for arm,r in output['arms'].items():
        wins=all_events[arm][8]
        extra=len(wins-base)
        r.update(beyond=extra,vs_names=compare(sites,wins,all_events['name8'][8]),
                 seconds_per_extra=(r['check_s']+r.get('gen_s',0))/extra if extra else None)
    if complete:
        for seed in (17,29):
            def event(arm,draw):
                k='wide-T' if (arm,seed,draw)==('reference',17,0) else f'draw-{arm}-{seed}-{draw}'
                return all_events[k]
            for arm in ('reference','large','compute'):
                a,b=event(arm,0),event(arm,1)
                restart=a[4]|b[4]
                output['repeat'][f'{arm}-{seed}']=dict(first=len(a[8]),second=len(b[8]),
                    both=len(a[8]&b[8]),union=len(a[8]|b[8]),restart=len(restart),
                    beyond=len(restart-base),vs_first=compare(sites,restart,a[8]))
            for draw in (0,1):
                ref,large,short=(event(arm,draw) for arm in ('reference','large','compute'))
                mix=ref[4]|large[4]
                output['pairs'][f'{seed}-{draw}']=dict(large=compare(sites,large[8],ref[8]),
                    compute=compare(sites,short[8],ref[8]),mix=len(mix),mix_extra=len(mix-base),
                    vs_ref=compare(sites,mix,ref[8]),vs_large=compare(sites,mix,large[8]))
    return output


if __name__=='__main__':
    import sys
    start()
    print(json.dumps(report(sys.argv[1:]!=['controls']),indent=2))
