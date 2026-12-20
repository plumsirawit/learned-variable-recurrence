"""E26 fresh offline replays, one complete pinned external module per process."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from multiprocessing import get_context
import json
import re
import sys
import time

from .control import start, blocked, atomic
from .data import sha
from .tau_order import OUT, DEST
from .tau_port import inspect_source

SCREEN='68c4825b8ea3b95c243e31dbb60ed14102e45e4ee4fb4775642e49d4fcd9139a'


def run(pair):
    r,attempt=pair
    if blocked():
        raise SystemExit('stopped')
    if not re.fullmatch('[a-f0-9]{40}',r['blob']):
        raise ValueError('invalid object')
    text=(OUT/(r['blob']+'.blob')).read_bytes().decode()
    rec=inspect_source(r,attempt,text,r['names'],DEST)
    if rec['names']!=r['names'] or rec['original_sha']!=r['sha256']:
        raise ValueError('replay drift')
    names=re.findall(r"^'([^\n]+)' (?:does not depend on any axioms|depends on axioms: )",rec['log'],re.M)
    ok=rec['rc']==0 and rec['valid']==r['names'] and Counter(names)==Counter(r['names'])
    return dict(blob=r['blob'],valid=ok,rc=rec['rc'],seconds=rec['seconds'],
                receipt=rec['key'],theorems=len(r['names']),chars=r['chars'])


def main(tag):
    start()
    raw=(DEST/'screen.json').read_bytes()
    if sha(raw)!=SCREEN:
        raise ValueError('unexpected manifest')
    rows=json.loads(raw)['rows']
    n,attempt,subset={'pair':(2,1,rows[:12]),'six':(6,2,rows[:12]),'rest':(6,1,rows[12:]),
                      'confirm':(6,2,rows[12:])}[tag]
    path=DEST/(tag+'.json')
    if path.exists():
        raise ValueError('preserve prior timing')
    if tag in ('rest','confirm'):
        pair,six=[json.loads((DEST/(k+'.json')).read_text()) for k in ('pair','six')]
        if [r['valid'] for r in pair['rows']]!=[r['valid'] for r in six['rows']] or six['wall']>pair['wall']:
            raise ValueError('review contention')
    t=time.monotonic()
    with ProcessPoolExecutor(n,mp_context=get_context('spawn')) as pool:
        results=list(pool.map(run,[(r,attempt) for r in subset]))
    wall=time.monotonic()-t
    stats=dict(tag=tag,workers=n,wall=wall,n=len(results),passes=sum(r['valid'] for r in results),
               names=sum(r['theorems'] for r in results if r['valid']),
               chars=sum(r['chars'] for r in results if r['valid']),seconds=sum(r['seconds'] for r in results),
               codes=Counter(r['rc'] for r in results))
    print(stats)
    atomic(path,json.dumps(dict(**stats,rows=results),indent=2))


if __name__=='__main__':
    main(sys.argv[1])
