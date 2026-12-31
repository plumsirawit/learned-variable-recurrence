"""Audit earlier greedy proofs independently and compare simple goal-conditioned simp."""
import json
import re
import time

from . import incremental
from .control import ROOT, start, blocked, atomic
from .data import sha
from .dev import certify, BAD
from .scale_panel import OUT
from .slate import support

DEST=ROOT/'names'
NAME=re.compile(r"(?<![\w'.])[A-Za-z_][A-Za-z_0-9']*(?:\.[A-Za-z_][A-Za-z_0-9']*)*(?![\w'.])")


def simp(row,i):
    goal=row['goal'].rsplit('⊢',1)[-1]
    ids=dict.fromkeys(w for w in NAME.findall(goal) if len(w)>=3 and not BAD.search(w))
    actions=[f'simp [{w}]' for w in sorted(ids,key=len,reverse=True)[:7]]
    actions.insert(1,'simp')
    return [(a,0) for a in actions+['']*(8-len(actions))]


def replay(arm,folder,rows,output=DEST,verifier=certify):
    path=output/f'{arm}-replay.json'
    if path.exists():
        return
    verified=[]
    info=json.loads((folder/arm/'summary.json').read_text())
    for i in info['solved']:
        row,prefix=rows[i]
        key=sha(json.dumps([arm,row,prefix]).encode())
        for job in sorted((folder/arm).glob(f'check-{i}-*.json')):
            result=json.loads(job.read_text())
            if result['key']!=key:
                raise ValueError('different panel')
            if result['why']=='verified':
                if blocked():
                    raise SystemExit('paused')
                again=verifier(prefix,row['decl'],result['action'])
                verified.append(dict(i=i,slot=job.stem,again=again))
    if set(info['solved'])!={r['i'] for r in verified}:
        raise ValueError('missing slots')
    valid=[r for r in verified if r['again']['why']=='verified']
    atomic(path,json.dumps(verified))
    print(arm,'verified',len(valid),'of',len(verified),'slots at',
          len({r['i'] for r in valid}),'roots',flush=True)


if __name__=='__main__':
    start()
    rows,ids=support()
    DEST.mkdir(exist_ok=True)
    for arm in ('lexical','scale-long-3','char-T-10','char-J-10'):
        replay(arm,OUT,rows)
    incremental.OUT=DEST
    incremental.stage('simpnames',rows,ids,propose_fn=simp,slots=8)
    replay('simpnames',DEST,rows)
