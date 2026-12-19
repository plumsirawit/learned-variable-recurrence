"""Fresh E12 sites and matched direct actions with cold replay."""
import json
import sys
import time

from . import incremental
from .chars import read
from .control import ROOT, SHARED, atomic, start, blocked
from .data import MATHLIB, sha, split_of
from .dev import panel, source_prefix
from .names import simp, replay
from .scale_eval import load
from .supply_generate import student

OUT=ROOT/'replicate'


def roots():
    old=panel(1312)
    used={r['file'] for r,p in old}
    seen={(r['file'],r['decl_line']) for r,p in old}
    data=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(data)!=json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
        raise ValueError('split drift')
    fresh,repeat=[],[]
    for row in sorted(map(json.loads,data.splitlines()),key=lambda r:sha(json.dumps(r,sort_keys=True).encode())):
        if blocked():
            raise SystemExit('interrupted')
        path=row['file']
        if split_of(path)!='dev' or not path.startswith('Mathlib/') or '..' in path:
            raise ValueError(path)
        key=(path,row['decl_line'])
        if key in seen or (path in used and len(repeat)>=318):
            continue
        lines=(MATHLIB/path).read_text().splitlines(keepends=True)
        prefix=source_prefix(lines,row['decl_line']-1,row['decl'])
        if prefix:
            seen.add(key)
            (repeat if path in used else fresh).append((row,prefix))
    if (len(fresh),len({r['file'] for r,p in fresh}),len(repeat))!=(194,66,318):
        raise ValueError('population drift')
    return fresh+repeat


class Guard:
    @staticmethod
    def stop():
        return blocked()


def generate(run,rows,ids,output=OUT):
    model=load(run)
    alphabet=read()
    key=sha((ROOT/run/'last.pt').read_bytes())
    folder=output/f'decode-{run}'
    predictions={}
    folder.mkdir(exist_ok=True)
    for pos in range(0,len(ids),16):
        if blocked():
            raise SystemExit('interrupted')
        batch=ids[pos:pos+16]
        goals=[rows[i][0]['goal'] for i in batch]
        expected=sha(json.dumps([batch,goals,key]).encode())
        dest=folder/f'{pos}.json'
        if not dest.exists():
            t,c=time.monotonic(),time.process_time()
            result=student(model,alphabet,Guard(),goals)
            atomic(dest,json.dumps(dict(key=expected,records=result,
                                        cpu_s=time.process_time()-c,wall_s=time.monotonic()-t)))
        info=json.loads(dest.read_text())
        if info['key']!=expected:
            raise ValueError('stale inference')
        for i,p in zip(batch,info['records'],strict=True):
            predictions[i]=[(p['text'],p['tokens'])]
    return predictions


def run(arms):
    start()
    rows=roots()
    OUT.mkdir(exist_ok=True)
    incremental.OUT=OUT
    info=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode())) for r,p in rows]
    path=OUT/'sites.json'
    if path.exists() and json.loads(path.read_text())!=info:
        raise ValueError('panel drift')
    atomic(path,json.dumps(info))
    base=incremental.stage('base',rows,list(range(len(rows))))
    replay('base',OUT,rows,output=OUT)
    ids=[i for i in range(len(rows)) if i not in base['solved']]
    for arm in arms:
        if arm=='names':
            incremental.stage(arm,rows,ids,propose_fn=lambda r,i:simp(r,i)[:4],slots=4)
        elif arm in ('char-T-10','char-J-10','seed29-T-10','seed29-J-10','wide-T-10','wide-J-10',
                     'wide-T-3','wide-J-3'):
            preds=generate(arm,rows,ids)
            incremental.stage(arm,rows,ids,propose_fn=lambda r,i:preds[i],slots=1)
        else:
            raise ValueError(arm)
        replay(arm,OUT,rows,output=OUT)


if __name__=='__main__':
    run(sys.argv[1:])
