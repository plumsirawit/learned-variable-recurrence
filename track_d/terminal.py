"""D1-E13. Mine independent, direct human closures only within the approved v2 pool."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import heapq
import json
import resource
import time

from .chars import read
from .cleanup import allowed
from .control import ROOT, SHARED, start, blocked, atomic
from .data import MATHLIB, REV, norm, sha
from .dev import source_prefix, _compile
from .expanded import OUT as V2, select

OUT=ROOT/'terminal'
CAP=16384


def lines(rel,oid):
    p=MATHLIB/rel
    raw=p.read_bytes()
    if p.is_symlink() or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=oid:
        raise ValueError('changed source')
    return raw.decode().splitlines(keepends=True)


def inventory():
    approved={p:oid for p,oid,n in select()}
    raw=(V2/'pairs.json').read_bytes()
    manifest=json.loads((V2/'trace_manifest.json').read_text())
    if manifest['revision']!=REV or sha(raw)!=manifest['pairs_sha256']:
        raise ValueError('pool changed')
    pairs={tuple(x) for x in json.loads(raw)}
    seen={norm(json.loads((ROOT/f'yield-screen/{i}.json').read_text())['row']['goal']) for i in range(1024)}
    eligible=[]
    for rel,oid,hash_trace in manifest['inputs']:
        if blocked():
            raise SystemExit('paused')
        if approved.get(rel)!=oid:
            raise ValueError('path outside the conservative prefix')
        raw=(SHARED/'traces'/(rel.replace('/','__')+'.json.gz')).read_bytes()
        if sha(raw)!=hash_trace:
            raise ValueError('trace mismatch')
        trace=json.loads(gzip.decompress(raw))
        if trace['file']!=rel or trace['errors']:
            raise ValueError('wrong source')
        source=lines(rel,oid)
        for r in trace['tactics']:
            if not r['first'] or r['decl_kind'] not in ('theorem','lemma') or not r['decl_line']:
                continue
            g,a=r['goals'],r['tactic'].strip()
            if (g,a) not in pairs or norm(g) in seen:
                continue
            line,name=r['decl_line'],r['decl']
            if not source_prefix(source,line-1,name):
                continue
            seen.add(norm(g))
            eligible.append(dict(rank=sha(f'D1-E13/{rel}/{line}'.encode()),file=rel,oid=oid,line=line,
                                 decl=name,goal=g,action=a))
    rows=heapq.nsmallest(CAP,eligible,key=lambda r:r['rank'])
    if not rows or len({r['rank'] for r in rows})!=len(rows):
        raise ValueError('missing or ambiguous site')
    print('available',len(eligible),'sample',len(rows),flush=True)
    return rows


def main():
    start()
    OUT.mkdir(exist_ok=True)
    t=time.monotonic()
    rows=inventory()
    alphabet=read()
    content=json.dumps(rows,ensure_ascii=False)
    path=OUT/'sources.json'
    if path.exists() and path.read_text()!=content:
        raise ValueError('site drift')
    atomic(path,content)
    if (OUT/'summary.json').exists():
        raise SystemExit('already completed')

    def job(i):
        if blocked():
            return
        row=rows[i]
        tac,name=row['action'],row['decl']
        key=sha(json.dumps(row).encode())
        dest=OUT/f'{i}.json'
        if not dest.exists():
            again=None
            if alphabet.example(row['goal'],tac) is None:
                first=dict(why='too_long',seconds=0.)
            elif not allowed(tac,name):
                first=dict(why='unsupported',seconds=0.)
            else:
                prefix=source_prefix(lines(row['file'],row['oid']),row['line']-1,name)
                first=_compile(prefix,name,tac,address_gib=32)
                if first['why']=='verified':
                    if blocked():
                        return
                    again=_compile(prefix,name,tac,address_gib=32)
            why='replay_failed' if again and again['why']!='verified' else first['why']
            atomic(dest,json.dumps(dict(key=key,first=first,again=again,why=why)))
        result=json.loads(dest.read_text())
        if (result['key']!=key or (result['why']=='verified' and
                (result['first']['why']!='verified' or (result['again'] or {}).get('why')!='verified'))):
            raise ValueError('invalid acceptance')
        return result

    results=[]
    with ThreadPoolExecutor(max_workers=6) as executor:
        for rec in executor.map(job,range(len(rows))):
            if rec is None:
                raise SystemExit('paused')
            results.append(rec)
            if len(results)%1024==0:
                print(len(results),round(time.monotonic()-t),flush=True)
    wins=[i for i,r in enumerate(results) if r['why']=='verified']
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    summary=dict(n=len(rows),manifest=sha(content.encode()),counts=Counter(r['why'] for r in results),
                 eligible=len(wins),distinct=len({rows[i]['action'] for i in wins}),
                 files=len({rows[i]['file'] for i in wins}),
                 first_s=sum(r['first']['seconds'] for r in results),
                 replay_s=sum(r['again']['seconds'] for r in results if r['again']),
                 wall_s=time.monotonic()-t,cpu_s=time.process_time()+child.ru_utime+child.ru_stime)
    body=json.dumps(wins)
    atomic(OUT/'wins.json',body)
    summary['wins_sha256']=sha(body.encode())
    atomic(OUT/'summary.json',json.dumps(summary,indent=2))
    print(summary,flush=True)


if __name__=='__main__':
    main()
