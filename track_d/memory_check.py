"""Post hoc replay only for infrastructure failures in E5 shared support."""
from .control import ROOT, start, blocked, atomic
from .dev import _compile, SAFE, BAD
from .scale_panel import roots, OUT
from .data import sha
import json


if __name__=='__main__':
    start()
    rows=roots()
    output=[]
    for arm in ('base','lexical'):
        for path in sorted((OUT/arm).glob('check-*.json')):
            if blocked():
                raise SystemExit('stopped')
            r=json.loads(path.read_text())
            if 'failed to create thread' not in r.get('tail',''):
                continue
            i=int(path.stem.split('-')[1])
            row,prefix=rows[i]
            tac=r['action']
            if r['key']!=sha(json.dumps([arm,row,prefix]).encode()):
                raise ValueError('stale input')
            if not SAFE.fullmatch(tac) or BAD.search(tac) or row['decl'] in tac.split():
                raise ValueError('unsupported action')
            result=_compile(prefix,row['decl'],tac,address_gib=32)
            again=None
            if result['why']=='verified':
                again=_compile(prefix,row['decl'],tac,address_gib=32)
            output.append(dict(arm=arm,path=path.name,first=result,again=again))
            print(path.name,result['why'],result.get('tail','')[:64])
    atomic(ROOT/'memory-check.json',json.dumps(output))
