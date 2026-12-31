"""Reconcile D0 mixed generation and independent verification, accounting for all slots."""
from collections import Counter
import json
import sys

from .control import ROOT, atomic, blocked, start
from .data import sha
from .fetch import REVS
from .mixed import manifest
from .verify import extract, check


def score(kind):
    start()
    out = ROOT/'mixed-checks'
    out.mkdir(exist_ok=True)
    panel = manifest()
    gen_s = peak = tokens = 0
    rows = []
    k = 4 if kind in REVS else 1
    for index in range(0,len(panel),4):
        batch = panel[index:index+4]
        if k == 4:
            info = json.loads((ROOT/'mixed'/f'{kind}-{index}.json').read_text())
            if info['revision'] != REVS[kind] or info['interrupted'] or len(info['rows']) != k*len(batch):
                raise ValueError('incomplete batch')
            gen_s += info['gen_s']
            peak = max(peak,info['peak_bytes'])
        for i,p in enumerate(batch):
            src = p.read_text().strip()
            for j in range(k):
                if blocked():
                    raise SystemExit('blocked')
                if k==4:
                    attempt = info['rows'][i*k+j]
                    if (attempt['sha256'],attempt['name'],attempt['k'])!=(sha(p.read_bytes()),p.stem,j+1):
                        raise ValueError('misaligned batch')
                    why,proof = extract(attempt['text'],src)
                    tokens += attempt['tokens']
                else:
                    if kind not in ('norm_num','decide'):
                        raise ValueError('unknown control')
                    why,proof = 'candidate',kind
                    attempt = dict(name=p.stem,k=1,tokens=0,finish='fixed')
                path = out/f'{kind}-{p.stem}-{j}.json'
                key = sha(json.dumps([src,attempt],sort_keys=True).encode())
                if not path.exists():
                    result = check(src,p.stem,proof) if proof else dict(why=why,seconds=0)
                    atomic(path,json.dumps(dict(result,proof=proof,key=key)))
                row = json.loads(path.read_text())
                if row['key']!=key:
                    raise ValueError('stale proof')
                rows.append(dict(row,name=p.stem,k=j+1,finish=attempt['finish'],tokens=attempt['tokens']))
    summary = dict(kind=kind,n=len(panel),attempts=len(rows),gen_s=gen_s,peak_bytes=peak,tokens=tokens,
                   verify_s=sum(r['seconds'] for r in rows),status=Counter(r['why'] for r in rows),
                   finish=Counter(r['finish'] for r in rows),solved={})
    for prefix in sorted({1,k}):
        summary['solved'][prefix] = sorted({r['name'] for r in rows
                                             if r['k']<=prefix and r['why']=='verified'})
    print(summary)
    atomic(out/f'{kind}.json',json.dumps(summary))


if __name__ == '__main__':
    score(sys.argv[1])
