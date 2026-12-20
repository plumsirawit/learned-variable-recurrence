"""E16 direct theorem dependencies and source spans from approved v2 modules only."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from .control import ROOT,atomic,blocked,start
from .data import REV,sha,split_of
from .novel import V2,load
from .terminal import lines
from .verify import LIBS,LEAN

OUT=ROOT/'proof-terms'
TEMPLATE=Path('track_d/proof_terms.lean.in')
BATCH=24


def batches():
    manifest=load(ROOT/'data-v2/trace_manifest.json',V2)
    if manifest['revision']!=REV:
        raise ValueError('bad revision')
    rows=[]
    for rel,oid,h in manifest['inputs']:
        if split_of(rel)!='train' or not rel.startswith('Mathlib/') or not rel.endswith('.lean'):
            raise ValueError('not training')
        parts=rel[:-5].split('/')
        if any(not p or any(not (s.isalnum() or s in "_'") for s in p) for p in parts):
            raise ValueError('unsafe module '+rel)
        rows.append(('.'.join(parts),rel,oid))
    if len(rows)!=3760:
        raise ValueError('wrong source count')
    return [rows[i:i+BATCH] for i in range(0,len(rows),BATCH)]


def program(group,template=TEMPLATE):
    imports='\n'.join('import '+'.'.join('«'+p+'»' for p in mod.split('.')) for mod,r,o in group)
    labels=json.dumps([m for m,r,o in group],ensure_ascii=False)
    return template.read_text().replace('-- APPROVED_IMPORTS',imports).replace('-- APPROVED_NAMES',labels)


def collect(j,group,*,out=OUT,template=TEMPLATE):
    if blocked():
        raise SystemExit('paused')
    dest=out/f'batch-{j}.json'
    code=program(group,template)
    key=sha(json.dumps([V2,group,code,REV,str(LEAN)]).encode())
    if dest.exists():
        data=load(dest)
        if data['key']!=key:
            raise ValueError('changed extraction')
        return data['stats']
    src={mod:lines(rel,oid) for mod,rel,oid in group}
    t=time.monotonic()
    with tempfile.NamedTemporaryFile('w',suffix='.lean',dir=out) as f:
        f.write(code)
        f.flush()
        p=subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1',f.name],
                         env=dict(os.environ,LEAN_PATH=LIBS),timeout=150,text=True,capture_output=True)
        if p.returncode:
            raise ValueError((p.stdout+p.stderr)[-540:])
    modules={}
    stats=Counter()
    records=[]
    actual=Counter()
    for line in p.stdout.splitlines():
        if line.startswith('TRACK_D_MODULE '):
            _,mod,count=line.split()
            if mod not in src or mod in modules:
                raise ValueError('duplicate module')
            modules[mod]=int(count)
        elif line.startswith('TRACK_D_TERM '):
            r=json.loads(line.split(' ',1)[1])
            source=src[r['module']]
            a,b,c,d=r['range']
            if not (1<=a<=c<=len(source) and 0<=b<len(source[a-1]) and 0<=d<=len(source[c-1])):
                raise ValueError('bad declaration range')
            if template==TEMPLATE:
                if not all(isinstance(q,str) for q in r['premises']):
                    raise ValueError('non-name')
                stats['with_premises']+=bool(r['premises'])
                stats['edges']+=len(r['premises'])
            elif r['kind'] not in ('def','inductive'):
                raise ValueError('unexpected constant')
            actual[r['module']]+=1
            records.append(r)
            stats['terms']+=1
    if set(src)!=set(modules) or any(actual[k]!=n for k,n in modules.items()):
        raise ValueError('incomplete extraction')
    stats.update(modules=len(modules))
    stats['seconds']=time.monotonic()-t
    atomic(dest,json.dumps(dict(key=key,stats=stats,rows=records)))
    return stats


if __name__=='__main__':
    start()
    OUT.mkdir(exist_ok=True)
    parts=batches()
    if sys.argv[1:]==['smoke']:
        print(collect(0,parts[0]))
    elif sys.argv[1:]==['all']:
        counts=Counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            for i,stats in enumerate(pool.map(collect,range(len(parts)),parts)):
                counts.update(stats)
                if i%20==0:
                    print(i,counts,flush=True)
        print(counts)
        atomic(OUT/'summary.json',json.dumps(dict(counts=counts,manifest=V2,reader=sha(TEMPLATE.read_bytes()))))
    else:
        raise ValueError('smoke or all')
