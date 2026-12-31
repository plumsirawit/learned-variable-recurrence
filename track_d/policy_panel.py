"""E37. Freeze fresh development site identities apart from verification outcomes."""
import json
import sys
from .control import ROOT,start,atomic,blocked
from .local_retrieval import propose
from .capacity_panel import controls
from .prospective import choose
from .restarts import read,digest,study

OUT=ROOT/'policy-panel'


def prepare(freeze=False):
    rows=choose(quiet=True,next_panel=True)
    manifest=[digest(r,p) for r,p in rows]
    path=OUT/'sites.json'
    if freeze and not path.exists():
        OUT.mkdir(exist_ok=True)
        atomic(path,json.dumps(manifest))
        print(len(rows),len({r['file'] for r,p in rows}),digest(manifest))
    if (len(rows)!=256 or read(path)!=manifest or len(set(manifest))!=256 or
        digest(manifest)!='5f1ab41665e4221d2e2cf0d21d0c53cc6d93b8c3f28b8df378e68f5ea281d05f'):
        raise ValueError('development sites changed')
    return rows,manifest


def slates(rows):
    actions={'recent':{},'controls':{}}
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('paused')
        actions['recent'][str(i)]=propose(r,p,i)[0]['recent']
        actions['controls'][str(i)]=['skip',*controls(r,i).values()]
    return actions


if __name__=='__main__':
    start()
    if sys.argv[1:] == ['freeze']:
        prepare(True)
    elif sys.argv[1:] == ['verify']:
        rows,manifest=prepare()
        tasks={str(i):(i,r,p,'') for i,(r,p) in enumerate(rows)}
        for arm,actions in slates(rows).items():
            if not (OUT/(arm+'.json')).exists():
                study(arm,tasks,actions,OUT,panels=[digest(manifest)])
    else:
        raise ValueError('freeze or verify')
