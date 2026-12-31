"""Review prior root populations and positive outcomes for incomplete source headers."""
import json
from .control import start,ROOT,atomic,blocked
from .capacity_panel import unbalanced
from .dev import panel


def read(p):
    return json.loads(p.read_text())


def run():
    start()
    history=panel(1312)
    result={}
    def inspect(tag,rows,solved):
        invalid=set()
        for i,r in enumerate(rows):
            if blocked():
                raise SystemExit('stopped')
            if unbalanced(r):
                invalid.add(i)
        result[tag]=dict(n=len(rows),invalid=len(invalid),positive_roots=len(solved),
                         invalid_positives=sorted(invalid&solved))
        print(tag,result[tag],flush=True)

    for tag,lo,hi,base in [('initial',0,96,'dev-*/summary.json'),
                           ('incremental',96,288,'incremental/*/summary.json'),
                           ('calibration',288,800,None),
                           ('scale',800,1312,'scale-panel/*/summary.json')]:
        ids=set()
        if base:
            for p in ROOT.glob(base):
                ids.update(read(p)['solved'])
        if tag=='scale':
            for p in list(ROOT.glob('cleanup/*/summary.json'))+list(ROOT.glob('names/*/summary.json')):
                ids.update(read(p)['solved'])
            for p in ROOT.glob('diversity/*/slots.json'):
                ids.update(read(p)['stats']['solved']['8'])
        inspect(tag,[r for r,prefix in history[lo:hi]],ids)
    for tag in ('replicate','direct'):
        ids=set()
        for p in (ROOT/tag).glob('*/summary.json'):
            ids.update(read(p)['solved'])
        inspect(tag,[dict(file=r['file'],decl_line=r['line']) for r in read(ROOT/tag/'sites.json')],ids)
    folder=ROOT/'yield-screen'
    rows=[]
    ids=set()
    fixes=read(folder/'reconciled.json')['reruns']
    for i in range(1024):
        rec=read(folder/f'{i}.json')
        rows.append(rec['row'])
        if any(fixes.get(f'{i}-{j}',a)['why']=='verified' for j,a in enumerate(rec['attempts'])):
            ids.add(i)
        for arm in ('H','F'):
            if read(ROOT/f'supply/{arm}/check-{i}.json')['why']=='verified':
                ids.add(i)
    inspect('train_screen',rows,ids)
    rows=[dict(file=r['file'],decl_line=r['line']) for r in read(ROOT/'terminal/sources.json')]
    inspect('terminal',rows,set(read(ROOT/'terminal/wins.json')))
    atomic(ROOT/'header-audit.json',json.dumps(result,indent=2))
    if any(r['invalid_positives'] for r in result.values()):
        raise ValueError('positive requires manual audit')


if __name__=='__main__':
    run()
