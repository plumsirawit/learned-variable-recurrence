"""Fresh E14 sites. Diagnostic application and separate clean verification."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import resource
import sys
import time

from .capacity import OUT
from .cleanup import POST,allowed
from .control import ROOT, SHARED, start, atomic, blocked
from .data import MATHLIB, sha, split_of
from .dev import panel, source_prefix, _compile
from .names import simp
from .progress import run as probe

PANEL=OUT/'panel'
FIXED=('aesop','grind','simp','name1','name2','name3','name4')


def roots():
    seen={(r['file'],r['decl_line']) for r,p in panel(1312)}
    for folder in ('replicate','direct'):
        seen.update((r['file'],r['line']) for r in json.loads((ROOT/f'{folder}/sites.json').read_text()))
    data=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if len(seen)!=2592 or sha(data)!=json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
        raise ValueError('changed dev support')
    result=[]
    for row in sorted(map(json.loads,data.splitlines()),key=lambda r:sha(json.dumps(r,sort_keys=True).encode())):
        if blocked():
            raise SystemExit('paused')
        rel=row['file']
        if split_of(rel)!='dev' or not rel.startswith('Mathlib/') or '..' in rel:
            raise ValueError(rel)
        key=(rel,row['decl_line'])
        if key in seen:
            continue
        source=(MATHLIB/rel).read_text().splitlines(keepends=True)
        prefix=source_prefix(source,row['decl_line']-1,row['decl'])
        if prefix:
            seen.add(key)
            result.append((row,prefix))
            if len(result)==512:
                return result
    raise ValueError('short panel')


def unbalanced(row):
    source=(MATHLIB/row['file']).read_text().splitlines(keepends=True)
    line=row['decl_line']-1
    head=''.join(source[line:line+12]).partition(':=')[0]
    return any(head.count(a)!=head.count(b) for a,b in ('()','[]','{}','⦃⦄'))


def controls(row,i):
    return dict(zip(FIXED,['aesop','grind','simp']+[a for a,n in simp(row,i)[:4]],strict=True))


def cold(prefix,name,tac,postlude):
    if blocked():
        raise SystemExit('paused')
    if not allowed(tac,name):
        raise ValueError('outside safety subset')
    script=tac+(POST if postlude else '')
    first=_compile(prefix,name,script,address_gib=32)
    again=None
    if first['why']=='verified':
        if blocked():
            raise SystemExit('paused')
        again=_compile(prefix,name,script,address_gib=32)
    ok=again is not None and again['why']=='verified'
    return dict(first=first,again=again,verified=ok,
                seconds=first['seconds']+(again['seconds'] if again else 0.))


def evaluate(i,row,prefix,actions,folder):
    if blocked():
        return
    dest=folder/f'{i}.json'
    key=sha(json.dumps([row,prefix,actions,POST]).encode())
    if dest.exists():
        rec=json.loads(dest.read_text())
        if rec['key']!=key:
            raise ValueError('stale result')
        return rec
    unique=list(dict.fromkeys(actions.values()))
    invalid=unbalanced(row)
    diagnostic=(dict(status='invalid_header',seconds=0.) if invalid
                else probe(prefix,row['decl'],unique))
    if diagnostic['status']=='ok':
        detail=diagnostic['rows']
    else:
        detail=[dict(status=diagnostic['status']) for tac in unique]
    checks=[]
    for tac,info in zip(unique,detail,strict=True):
        entry=dict(tac=tac,diagnostic=info,permitted=allowed(tac,row['decl']))
        if entry['permitted'] and not invalid:
            entry['direct']=cold(prefix,row['decl'],tac,False)
            if not entry['direct']['verified'] and info['status']=='changed':
                entry['post']=cold(prefix,row['decl'],tac,True)
        checks.append(entry)
    record=dict(key=key,slots={k:unique.index(v) for k,v in actions.items()},
                probe=diagnostic,checks=checks)
    atomic(dest,json.dumps(record))
    return record


def summarize(records):
    counts={}
    for arm in records[0]['slots']:
        attempts=[r['checks'][r['slots'][arm]] for r in records]
        counts[arm]=dict(states=Counter(a['diagnostic']['status'] for a in attempts),
                         permitted=sum(a['permitted'] for a in attempts),
                         direct=sum(a.get('direct',{}).get('verified',False) for a in attempts),
                         followup=sum(a.get('post',{}).get('verified',False) for a in attempts),
                         check_s=sum(a.get(k,{}).get('seconds',0.) for a in attempts for k in ('direct','post')))
    return counts


def study(rows,tag,slates,workers=6):
    t=time.monotonic()
    cpu=time.process_time()
    prior=resource.getrusage(resource.RUSAGE_CHILDREN)
    folder=PANEL/tag
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/'summary.json').exists():
        raise SystemExit('already completed')
    def work(i):
        return evaluate(i,*rows[i],slates[i],folder)

    records=[]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for r in pool.map(work,range(len(rows))):
            if r is None:
                raise SystemExit('paused')
            records.append(r)
            if len(records)%64==0:
                print(tag,len(records),round(time.monotonic()-t),flush=True)
    used=resource.getrusage(resource.RUSAGE_CHILDREN)
    stats=dict(summary=summarize(records),n=len(rows),wall_s=time.monotonic()-t,
               cpu_s=time.process_time()-cpu+used.ru_utime+used.ru_stime-prior.ru_utime-prior.ru_stime,
               probe_s=sum(r['probe']['seconds'] for r in records),
               actual_check_s=sum(a.get(k,{}).get('seconds',0.) for r in records
                                  for a in r['checks'] for k in ('direct','post')))
    atomic(folder/'summary.json',json.dumps(stats,indent=2))
    print(stats,flush=True)


def main():
    start()
    rows=roots()
    PANEL.mkdir(exist_ok=True,parents=True)
    info=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode())) for r,p in rows]
    path=PANEL/'sites.json'
    if path.exists() and json.loads(path.read_text())!=info:
        raise ValueError('site drift')
    atomic(path,json.dumps(info))
    slates=[controls(row,i) for i,(row,prefix) in enumerate(rows)]
    if sys.argv[1:]==['smoke']:
        for i in (0,1,2):
            r=probe(rows[i][1],rows[i][0]['decl'],list(slates[i].values()))
            print(i,r['status'],r.get('tail','')[-300:], [v['status'] for v in r.get('rows',[])])
        return
    study(rows,'controls',slates)


if __name__=='__main__':
    main()
