"""E29. Bounded proof-term rendering from screened E16 source identities only."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from .control import ROOT, start, atomic, blocked
from .data import REV,sha
from .lean_workers import available
from .novel import load, V2
from .proof_terms import OUT as TERMS, batches, program
from .richer import extract, OUT as RICH, FORBIDDEN
from .terminal import lines
from .verify import LEAN,LIBS

TEMPLATE=Path('track_d/kernel_text.lean.in')
OUT=ROOT/'kernel-text'


def approved():
    metadata=load(RICH/'summary.json')
    refs=load(RICH/'sources.json',metadata['source_sha'])
    if metadata['manifest']!=V2 or len(refs)!=66972:
        raise ValueError('source selection drift')
    return {(r['file'],r['line'],r['text']) for r in refs}


def select(j,group,refs):
    data=load(TERMS/f'batch-{j}.json')
    if data['key']!=sha(json.dumps([V2,group,program(group),REV,str(LEAN)]).encode()):
        raise ValueError('earlier extractor drift')
    source={m:(p,lines(p,oid)) for m,p,oid in group}
    accepted={}
    for r in data['rows']:
        path,src=source[r['module']]
        parts=extract(src,r)
        if not parts:
            continue
        text,_,_,line,_=parts
        digest=sha(text.encode())
        if (path,line,digest) not in refs:
            continue
        name=r['decl']
        if name in accepted or any(c in name for c in ('"','\\','\n','\r')):
            raise ValueError('unsafe or duplicate theorem')
        accepted[name]=dict(module=r['module'],source=digest,line=line,span=r['range'])
    return accepted


def collect(j,group,refs,limit=None):
    if blocked() or available()<60:
        raise SystemExit('stop or memory')
    chosen=select(j,group,refs)
    if limit:
        chosen=dict(list(chosen.items())[:limit])
    pre=program(group)
    imports=pre.split('import Lean\n',1)[1].split('open Lean',1)[0].strip()
    text=TEMPLATE.read_text().replace('-- APPROVED_IMPORTS',imports)
    text=text.replace('-- APPROVED_NAMES',json.dumps([v[0] for v in group],ensure_ascii=False))
    text=text.replace('-- THEOREM_NAMES',json.dumps(list(chosen),ensure_ascii=False))
    key=sha(json.dumps([group,chosen,V2,REV,str(LEAN),text]).encode())
    path=OUT/(f'smoke-{j}.json' if limit else f'batch-{j}.json')
    if path.exists():
        data=load(path)
        if data['key']!=key:
            raise ValueError('manifest mismatch')
        return data['stats']
    t=time.monotonic()
    with tempfile.NamedTemporaryFile('w',suffix='.lean',dir=OUT) as f:
        f.write(text)
        f.flush()
        p=subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1',f.name],
                         env=dict(os.environ,LEAN_PATH=LIBS),timeout=300,text=True,capture_output=True)
        if p.returncode:
            raise ValueError((p.stdout+p.stderr)[-600:])
    records={}
    tally=Counter()
    for line in p.stdout.splitlines():
        if not line.startswith('TRACK_D_TEXT '):
            continue
        entry=json.loads(line.split(' ',1)[1])
        name=entry['decl']
        ref=chosen[name]
        if name in records or ref['module']!=entry['module'] or entry['range']!=ref['span']:
            raise ValueError('changed term identity')
        ty,body=entry['type'],entry['proof']
        code='theorem '+name+' : '+ty+' := '+body
        flag=('printer' if not ty or not body else
              'elision' if any(s in code for s in ('⋯','…','<failed','<not-available','[anonymous]')) else
              'unsupported' if FORBIDDEN.search(code) or '#eval' in code else
              'long' if len(code)>8192 else 'retained')
        tally[flag]+=1
        records[name]=dict(**ref,flag=flag,rendered=sha(code.encode()),code=code if flag=='retained' else '')
        if flag=='retained':
            tally['chars']+=len(code)
    if set(records)!=set(chosen):
        raise ValueError(('incomplete',len(records),len(chosen)))
    tally.update(terms=len(chosen))
    tally['seconds']=time.monotonic()-t
    atomic(path,json.dumps(dict(key=key,stats=tally,records=records)))
    print(j,tally,flush=True)
    return tally


def main(mode):
    start()
    OUT.mkdir(exist_ok=True)
    refs=approved()
    groups=batches()
    if mode=='smoke':
        collect(0,groups[0],refs,20)
        return
    if mode not in ('sample','all'):
        raise ValueError(mode)
    indices=range(len(groups)) if mode=='all' else [0,32,64,96,128,156]
    total=Counter()
    with ThreadPoolExecutor(max_workers=6) as pool:
        for r in pool.map(lambda j:collect(j,groups[j],refs),indices):
            total.update(r)
    print(total)
    atomic(OUT/(mode+'.json'),json.dumps(dict(revision=REV,manifest=V2,template=sha(TEMPLATE.read_bytes()),
            groups=list(indices),stats=total),indent=2))


if __name__=='__main__':
    main(sys.argv[1])
