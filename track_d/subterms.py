"""E50. Read bounded proof subterms of E29-screened source declarations."""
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
from .data import REV,sha
from .kernel_text import OUT as K,V2,load,available,program,batches,LEAN,LIBS

OUT=ROOT/'subterms'
TEMPLATE=Path('track_d/subterms.lean.in')
SOURCE='5b7da65b213e1a0c319749b45ee10b8e6618ac92982e257e801fddadff3e08a9'


def inventory():
    meta=load(K/'pool.json',SOURCE)
    items=load(K/'sources.json',meta['refs_sha'])
    if meta['manifest']!=V2 or len(items)!=54936:
        raise ValueError('kernel parent mismatch')
    refs=[{} for _ in range(157)]
    for item in items:
        group=refs[item['group']]
        if item['name'] in group:
            raise ValueError('duplicate key')
        group[item['name']]=item
    return meta,refs


def collect(j,parts,meta,refs,smoke):
    if blocked() or available()<60:
        raise SystemExit('paused or memory floor')
    records=load(K/f'batch-{j}.json',meta['inputs'][j])['records']
    chosen={}
    for name,item in refs[j].items():
        rec=records[name]
        if rec['source']!=item['source'] or rec['rendered']!=item['rendered'] or rec['flag']!='retained':
            raise ValueError('source drift')
        chosen[name]={k:rec[k] for k in ('module','source','line','span')}
        if smoke and len(chosen)==20:
            break
    imports=program(parts).split('import Lean\n',1)[1].split('open Lean',1)[0].strip()
    text=TEMPLATE.read_text().replace('-- APPROVED_IMPORTS',imports)
    text=text.replace('-- APPROVED_NAMES',json.dumps([v[0] for v in parts],ensure_ascii=False))
    text=text.replace('-- THEOREM_NAMES',json.dumps(list(chosen),ensure_ascii=False))
    key=sha(json.dumps([SOURCE,REV,str(LEAN),text,chosen]).encode())
    path=OUT/('smoke-data.json' if smoke else f'batch-{j}.json')
    if path.exists():
        d=load(path)
        if d['key']!=key:
            raise ValueError('changed program')
        return d['stats']
    t=time.monotonic()
    with tempfile.NamedTemporaryFile('w',suffix='.lean',dir=OUT) as f:
        f.write(text)
        f.flush()
        p=subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1',f.name],
                         env=dict(os.environ,LEAN_PATH=LIBS),timeout=420,text=True,capture_output=True)
        if p.returncode:
            raise ValueError('\n'.join(x for x in p.stdout.splitlines() if not x.startswith('TRACK_D_SUB '))[-1300:]+p.stderr[-200:])
    result={}
    stats=Counter()
    for line in p.stdout.splitlines():
        if not line.startswith('TRACK_D_SUB '):
            continue
        v=json.loads(line.split(' ',1)[1])
        name=v['decl']
        r=chosen[name]
        if name in result or (v['module'],v['range'])!=(r['module'],r['span']):
            raise ValueError('theorem mismatch')
        result[name]=v
        stats.update(terms=1,visited=v['count'],errors=v['errors'],pairs=len(v['pairs']),
                     chars=sum(len(g)+len(b) for g,b in v['pairs']),used=int(bool(v['pairs'])))
    if set(result)!=set(chosen):
        raise ValueError('incomplete run')
    stats['seconds']=time.monotonic()-t
    atomic(path,json.dumps(dict(key=key,stats=stats,records=result),ensure_ascii=False))
    print(j,stats,flush=True)
    return stats


def main(mode):
    start()
    OUT.mkdir(exist_ok=True)
    meta,refs=inventory()
    parts=batches()
    targets={'smoke':[0],'sample':[0,32,64,96,128,156],'all':list(range(157))}[mode]
    total=Counter()
    with ThreadPoolExecutor(max_workers=5) as pool:
        for x in pool.map(lambda j:collect(j,parts[j],meta,refs,mode=='smoke'),targets):
            total.update(x)
    paths=[OUT/('smoke-data.json' if mode=='smoke' else f'batch-{j}.json') for j in targets]
    atomic(OUT/(mode+'.json'),json.dumps(dict(source=SOURCE,revision=REV,template=sha(TEMPLATE.read_bytes()),
           indices=targets,inputs=[sha(p.read_bytes()) for p in paths],stats=total)))
    print(total)


if __name__=='__main__':
    main(sys.argv[1])
