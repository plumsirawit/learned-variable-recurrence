"""E37. Seal the new development panel after a third fresh-name check."""
import json

from .control import start,blocked,atomic
from .lean_workers import LeanPool
from .local_audit import check
from .policy_panel import prepare,slates,OUT
from .restarts import read,digest,candidate


def confirm():
    start()
    rows,manifest=prepare()
    jobs={}
    expected={}
    for arm,actions in slates(rows).items():
        r=read(OUT/f'{arm}.json')
        if r['panels']!=[digest(manifest)] or r['actions']!=digest(actions) or r['tag']!=arm:
            raise ValueError('slate drift')
        expected[arm]=digest(r)
        for i,(row,p) in enumerate(rows):
            if blocked():
                raise SystemExit('paused')
            for t,k in zip(actions[str(i)],r['slots'][str(i)],strict=True):
                rec=candidate((i,row,p,''),t)
                if (rec and rec[0])!=k:
                    raise ValueError('script changed')
                if not k:
                    continue
                verdict=read(OUT/'checks'/(k+'.json'))
                if verdict['key']!=k:
                    raise ValueError('stale receipt')
                if verdict['first']['why']=='verified' and verdict['again']['why']=='verified':
                    jobs[k]=(row,p,rec[-1])
    (OUT/'suffix').mkdir(exist_ok=True)
    with LeanPool(max_workers=6) as pool:
        outcomes=dict(pool.map(lambda item:check(OUT,item),jobs.items()))
    receipt=dict(sites=digest(manifest),sources=expected,outcomes=outcomes)
    atomic(OUT/'confirmed.json',json.dumps(receipt))


if __name__=='__main__':
    confirm()
