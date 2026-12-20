"""E56. Stratified private Tau Ceti intake. Never run source files or fit on them."""
from collections import Counter
import json
import re
import sys
import time
from .control import atomic,start,blocked
from .data import sha
from .tau_order import OUT,REV,REPO,LICENSE,EXCLUDE,fetch,tree,inventory
from .tau_sample import SUBJECTS

DEST=OUT.parent/'tau-strata'
K=64
LIMIT=10_000_000
SKIP=re.compile(r'(?i)benchmark|putnam|olympiad|competition|mini.?f2f|proofnet|crypto|cipher|rsa\b|ellipticcurve|discretelog|factorization|latticecrypto|challenge|contest')


def plan():
    root=tree(REV)
    if sha(fetch('LICENSE',root['LICENSE']))!=LICENSE:
        raise ValueError('license drift')
    mods=tree(root['TauCeti']['sha'])
    prior=json.loads((OUT/'summary.json').read_bytes())
    groups={}
    total=0
    for subject in SUBJECTS:
        if subject=='Order':
            continue
        folder=mods[subject]['sha']
        obj=tree(folder,True)
        files={k:v for k,v in obj.items() if k.endswith('.lean') and v['mode']=='100644'}
        if prior['directories'][subject]!=dict(n=len(files),bytes=sum(z['size'] for z in files.values())):
            raise ValueError('file count drift')
        pool={f'TauCeti/{subject}/{k}':v for k,v in files.items() if v['size']<=150000
              and not EXCLUDE.search(k) and not SKIP.search(k) and re.fullmatch('[A-Za-z0-9_./-]+',k) and '..' not in k}
        chosen=sorted(pool,key=lambda k:sha(('E56/File/'+k).encode()))[:K]
        assert len(chosen)==K
        groups[subject]=dict(tree=folder,n=len(pool),bytes=sum(z['size'] for z in pool.values()),
                             chosen={k:pool[k] for k in chosen})
        total+=sum(pool[k]['size'] for k in chosen)
    if total>LIMIT:
        raise ValueError('sample too large')
    return dict(rev=REV,repository=REPO,license=LICENSE,groups=groups,total=total)


def main(mode):
    start()
    DEST.mkdir(exist_ok=True)
    p=plan()
    print(p['total'],{s:g['n'] for s,g in p['groups'].items()})
    path=DEST/'plan.json'
    if mode=='plan':
        atomic(path,json.dumps(p,indent=2))
        return
    if mode!='fetch' or p!=json.loads(path.read_bytes()):
        raise ValueError('plan drift')
    rows=[]
    for s,g in p['groups'].items():
        for name,obj in g['chosen'].items():
            if blocked():
                raise SystemExit('stopped')
            if not (OUT/(obj['sha']+'.blob')).is_file():
                time.sleep(.5)
            rows.append(dict(subject=s,**inventory(name,obj)))
        print(s,Counter(f for r in rows if r['subject']==s for f in r['flags']),flush=True)
    atomic(DEST/'inventory.json',json.dumps(dict(plan=sha(path.read_bytes()),rows=rows),indent=2))


if __name__=='__main__':
    main(sys.argv[1])
