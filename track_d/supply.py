"""E11 one-slot training supply and double-checking. No development prompts."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import resource
import sys
import time

from .chars import read
from .cleanup import allowed
from .control import ROOT, start, atomic, blocked
from .data import sha
from .dev import _compile
from .names import simp
from .yield_screen import examples, N

OUT=ROOT/'supply'


def train_roots():
    rows=examples()
    for i,(row,prefix) in enumerate(rows):
        r=json.loads((ROOT/f'yield-screen/{i}.json').read_text())
        if r['row']!=row:
            raise ValueError('changed training inputs')
    if len(rows)!=N or len({r['goal'] for r,p in rows})!=N:
        raise ValueError('duplicate train goal')
    return rows


def actions(arm,rows):
    if arm=='H':
        return [r['tactic'] for r,p in rows]
    if arm=='F':
        return [simp(r,i)[0][0] for i,(r,p) in enumerate(rows)]
    proposals=[]
    for i in range(0,N,16):
        batch=json.loads((OUT/f'{arm}/batch-{i}.json').read_text())
        if batch['arm']!=arm or batch['offset']!=i:
            raise ValueError('wrong source')
        for data,(row,prefix) in zip(batch['rows'],rows[i:i+16],strict=True):
            if data['key']!=sha(json.dumps([row,prefix]).encode()):
                raise ValueError('wrong root')
            proposals.append(data['text'])
    return proposals


def check(arm,rows):
    if arm not in ('H','F','B','S'):
        raise ValueError(arm)
    folder=OUT/arm
    folder.mkdir(exist_ok=True,parents=True)
    if (folder/'summary.json').exists():
        return
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    begin=time.monotonic()
    cpu=time.process_time()
    alphabet=read()
    tactics=actions(arm,rows)

    def job(i):
        if blocked():
            return
        row,prefix=rows[i]
        tac=tactics[i]
        path=folder/f'check-{i}.json'
        key=sha(json.dumps([row,prefix,tac,arm]).encode())
        if not path.exists():
            if not allowed(tac,row['decl']):
                first=dict(why='unsupported',seconds=0.)
            else:
                first=_compile(prefix,row['decl'],tac,address_gib=32)
            again=None
            if first['why']=='verified':
                if blocked():
                    return
                again=_compile(prefix,row['decl'],tac,address_gib=32)
            why='replay_failed' if again and again['why']!='verified' else first['why']
            eligible=why=='verified' and alphabet.example(row['goal'],tac) is not None
            atomic(path,json.dumps(dict(key=key,why=why,eligible=eligible,first=first,again=again,tac=tac)))
        result=json.loads(path.read_text())
        if key!=result['key']:
            raise ValueError('input mismatch')
        return result

    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(job,range(N)))
    if None in results:
        raise SystemExit('interrupted')
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    verified=[i for i,r in enumerate(results) if r['why']=='verified']
    eligible=[i for i,r in enumerate(results) if r['eligible']]
    stats=dict(arm=arm,verified=len(verified),eligible=len(eligible),distinct=len(set(tactics)-{''}),
               distinct_targets=len({tactics[i] for i in eligible}),
               copied_human=sum(tactics[i]==rows[i][0]['tactic'] for i in eligible),
               why=Counter(r['why'] for r in results),
               first_s=sum(r['first']['seconds'] for r in results),
               replay_s=sum(r['again']['seconds'] for r in results if r['again']),
               wall_s=time.monotonic()-begin,
               cpu_s=time.process_time()-cpu+after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)
    atomic(folder/'summary.json',json.dumps(stats,indent=2))
    print(stats,flush=True)


if __name__=='__main__':
    start()
    rows=train_roots()
    for a in sys.argv[1:]:
        check(a,rows)
