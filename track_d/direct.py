"""D1-E13b new-site prefix checks and matched greedy continuation readout."""
import json
import re
import sys
from . import incremental
from .cleanup import allowed
from .control import ROOT, SHARED, start, atomic, blocked
from .data import MATHLIB, sha, split_of
from .dev import panel, source_prefix, _compile
from .names import replay,simp
from .replicate import generate

OUT=ROOT/'direct'


def roots():
    seen={(r['file'],r['decl_line']) for r,p in panel(1312)}
    seen.update((r['file'],r['line']) for r in json.loads((ROOT/'replicate/sites.json').read_text()))
    data=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if len(seen)!=1824 or sha(data)!=json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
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
            if len(result)==768:
                return result
    raise ValueError('short panel')


def direct(prefix,name,tac):
    if not allowed(tac,name):
        return dict(why='unsupported',seconds=0.)
    return _compile(prefix,name,tac,address_gib=32)


def run(arms):
    start()
    rows=roots()
    OUT.mkdir(exist_ok=True)
    incremental.OUT=OUT
    info=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode())) for r,p in rows]
    path=OUT/'sites.json'
    if path.exists() and json.loads(path.read_text())!=info:
        raise ValueError('site drift')
    atomic(path,json.dumps(info))
    base=incremental.stage('base',rows,list(range(len(rows))),verifier=direct)
    replay('base',OUT,rows,output=OUT,verifier=direct)
    ids=[i for i in range(len(rows)) if i not in base['solved']]
    for arm in arms:
        if arm=='names':
            incremental.stage(arm,rows,ids,propose_fn=lambda r,i:simp(r,i)[:4],slots=4,verifier=direct)
        elif re.fullmatch(r'(?:char-T-10|seed29-T-10|terminal-[AMV]-(?:17|29))',arm):
            preds=generate(arm,rows,ids,output=OUT)
            incremental.stage(arm,rows,ids,propose_fn=lambda r,i:preds[i],slots=1,verifier=direct)
        else:
            raise ValueError(arm)
        replay(arm,OUT,rows,output=OUT,verifier=direct)


if __name__=='__main__':
    run(sys.argv[1:])
