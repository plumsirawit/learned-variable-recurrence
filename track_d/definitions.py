"""E31. Count definitions and adjoining mathematical prose inside approved training modules."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
from .control import ROOT,start,blocked,atomic
from .data import REV,sha
from .lean_workers import available
from .novel import V2
from .proof_terms import batches,collect

OUT=ROOT/'definitions'
TEMPLATE=Path('track_d/definitions.lean.in')


def inventory(mode):
    start()
    OUT.mkdir(exist_ok=True)
    parts=batches()
    if mode not in ('smoke','all') or len(parts)!=157:
        raise ValueError('unknown request')
    order=[0,32,64,96,128,156] if mode=='smoke' else list(range(len(parts)))
    def one(j):
        if blocked() or available()<60:
            raise SystemExit('stop or memory')
        return collect(j,parts[j],out=OUT,template=TEMPLATE)
    counts=Counter()
    with ThreadPoolExecutor(max_workers=6) as pool:
        for j,stats in zip(order,pool.map(one,order),strict=True):
            counts.update(stats)
            if j%20==0:
                print(j,counts,flush=True)
    print(counts)
    atomic(OUT/(mode+'.json'),json.dumps(dict(counts=counts,manifest=V2,revision=REV,
           reader=sha(TEMPLATE.read_bytes()),groups=order)))


if __name__=='__main__':
    inventory(sys.argv[1])
