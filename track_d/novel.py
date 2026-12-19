"""E15 verified demonstration supply outside v1. Train only."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import resource
import sys
import time

from .chars import read as alphabet
from .cleanup import allowed
from .control import ROOT,start,blocked,atomic
from .data import REV,sha,split_of,norm
from .dev import _compile,source_prefix
from .names import simp
from .terminal import OUT as HUMAN,lines
from .transition import mentions

OUT=ROOT/'novel'
V1='3f18e11477410766571319a29ee84f6e5a8a697dbc9d09f54135048a47ea3010'
V2='68bfe91ffb37a8c62cf0b7beef5efc77f95815118524fc8979f1e08c36e1a8cc'
INV='48171201836dc2a40c469ad787cf03736927444ab96bbb84160234a8782a9e68'
N=8192
SITE_SHA='8fa27474684949434dfe2fb9d8dbbd167cd89c7d5861ec9db2ad9c202c014b7b'


def ensure():
    if blocked():
        raise SystemExit('stopped')


def load(p,digest=None):
    data=p.read_bytes()
    if digest and sha(data)!=digest:
        raise ValueError('changed data '+p.name)
    return json.loads(data)


def key(value):
    return sha(json.dumps(value).encode())


def prefix(row):
    source=lines(row['file'],row['oid'])
    i=row['line']-1
    p=source_prefix(source,i,row['decl'])
    if not p:
        raise ValueError('missing prefix')
    h=''.join(source[i:i+12]).partition(':=')[0]
    if any(h.count(a)!=h.count(b) for a,b in ('()','[]','{}','⦃⦄')):
        return None
    return p


def preflight():
    OUT.mkdir(exist_ok=True)
    v1=load(ROOT/'trace_manifest.json',V1)
    v2=load(ROOT/'data-v2/trace_manifest.json',V2)
    if v1['revision']!=REV or v2['revision']!=REV:
        raise ValueError('revision drift')
    files={p for p,h in v1['inputs']}
    approved={p:oid for p,oid,h in v2['inputs']}
    old={norm(g) for g,t in load(ROOT/'pairs.json',v1['pairs_sha256'])}
    eligible=[]
    counts=Counter()
    for i,row in enumerate(load(HUMAN/'sources.json',INV)):
        ensure()
        path=row['file']
        if split_of(path)!='train' or approved.get(path)!=row['oid']:
            raise ValueError('invalid source')
        if path in files:
            counts['v1_file']+=1
        elif norm(row['goal']) in old:
            counts['v1_goal']+=1
        elif not prefix(row):
            counts['header']+=1
        else:
            eligible.append(i)
    chosen=eligible[:N]
    if len(chosen)!=N:
        raise ValueError(len(chosen))
    manifest=dict(v1=V1,v2=V2,inventory=INV,available=len(eligible),excluded=counts,ids=chosen)
    dest=OUT/'sites.json'
    if dest.exists() and load(dest)!=manifest:
        raise ValueError('sample drift')
    atomic(dest,json.dumps(manifest))
    print(counts,len(eligible),sha(dest.read_bytes()),flush=True)


def sources():
    meta=load(OUT/'sites.json',SITE_SHA)
    allrows=load(HUMAN/'sources.json',INV)
    ids=meta['ids']
    if len(ids)!=N or len(set(ids))!=N or (meta['v1'],meta['v2'])!=(V1,V2):
        raise ValueError('sites')
    return [(i,allrows[i]) for i in ids]


def proposals(arm,rows):
    if arm=='H':
        return [r['action'] for i,r in rows]
    if arm=='F':
        return [simp(r,i)[0][0] for i,r in rows]
    from .novel_generate import revision
    rev=revision(arm)
    actions=[]
    for off in range(0,len(rows),16):
        data=load(OUT/arm/f'batch-{off}.json')
        if (data['revision']!=rev or data['arm']!=arm or data['offset']!=off or
                data['keys']!=[key(t) for t in rows[off:off+16]]):
            raise ValueError('wrong rollout')
        actions.extend(r['text'] for r in data['rows'])
    if len(actions)!=N:
        raise ValueError('truncated rollout')
    return actions


def verify(arm,rows):
    begin=time.monotonic()
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=time.process_time()
    folder=OUT/arm
    folder.mkdir(exist_ok=True)
    if (folder/'verified.json').exists():
        return
    chars=alphabet()
    actions=proposals(arm,rows)
    cache=OUT/'checks'
    cache.mkdir(exist_ok=True)
    def work(j):
        ensure()
        i,row=rows[j]
        name,tac=row['decl'],actions[j]
        if chars.example(row['goal'],tac) is None:
            return 'too_long',0.
        if not allowed(tac,name) or mentions(name,tac):
            return 'unsupported',0.
        if arm=='H':
            rec=load(HUMAN/f'{i}.json')
            if rec['key']!=key(row):
                raise ValueError('human source drift')
        else:
            k=key([i,row,tac])
            path=cache/(k+'.json')
            if not path.exists():
                p=prefix(row)
                if p is None:
                    raise ValueError('incomplete header')
                first=_compile(p,name,tac,address_gib=32)
                why=first['why']
                again=None
                if why=='verified':
                    ensure()
                    again=_compile(p,name,tac,address_gib=32)
                    if again['why']!='verified':
                        why='replay_failed'
                atomic(path,json.dumps(dict(key=k,why=why,first=first,again=again)))
            rec=load(path)
            if rec['key']!=k:
                raise ValueError('cache drift')
        if rec['why']=='verified' and any(rec[x]['why']!='verified' for x in ('first','again')):
            raise ValueError('missing cold proof')
        return rec['why'],rec['first']['seconds']+(rec['again']['seconds'] if rec['again'] else 0.)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=[]
        for r in pool.map(work,range(len(rows))):
            results.append(r)
            if len(results)%1024==0:
                print(arm,len(results),round(time.monotonic()-begin),flush=True)
    wins=[j for j,(status,s) in enumerate(results) if status=='verified']
    used=resource.getrusage(resource.RUSAGE_CHILDREN)
    stats=dict(counts=Counter(s for s,t in results),verified=len(wins),distinct=len({actions[j] for j in wins}),
               copied=sum(actions[j]==rows[j][1]['action'] for j in wins),check_s=sum(t for s,t in results),
               wall_s=time.monotonic()-begin,cpu_s=time.process_time()-cpu+
               used.ru_utime+used.ru_stime-before.ru_utime-before.ru_stime)
    ensure()
    atomic(folder/'verified.json',json.dumps(dict(stats=stats,wins=wins,actions_sha=key(actions),sites=SITE_SHA)))
    print(arm,stats,flush=True)


if __name__=='__main__':
    start()
    if sys.argv[1:]==['preflight']:
        preflight()
    else:
        rows=sources()
        for arm in sys.argv[1:]:
            verify(arm,rows)
