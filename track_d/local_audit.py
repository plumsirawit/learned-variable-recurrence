"""Rebuild and cold-check accepted E33 scripts under fresh theorem names."""
from collections import Counter
import json
import re
import sys

from .action_support import controls
from .control import atomic,blocked,start
from .dev import _compile
from .lean_workers import LeanPool
from .local_retrieval import OUT,ARMS,propose,panel
from .restarts import candidate,read,digest


def rename(prefix,r,key):
    s=prefix.splitlines(keepends=True)
    line=r['decl_line']-1
    fresh=r['decl']+'_trackDCheck'+key[:24]
    target=r['decl']
    pos=re.match(r'^(?:theorem|lemma) +'+re.escape(target)+r'(?=[\s:({\[])',s[line])
    if not pos or fresh in prefix:
        raise ValueError('unexpected header')
    end=pos.end()
    s[line]=s[line][:end-len(target)]+fresh+s[line][end:]
    return ''.join(s),fresh


def check(folder,item):
    if blocked():
        raise SystemExit('stopped')
    key,(r,p,script)=item
    path=folder/'suffix'/(key+'.json')
    prefix,decl=rename(p,r,key)
    context=digest(prefix,decl,script)
    if not path.exists():
        result=_compile(prefix,decl,script,address_gib=32)
        atomic(path,json.dumps(dict(context=context,result=result)))
    data=read(path)
    if data['context']!=context:
        raise ValueError('context mismatch')
    return key,data['result']['why']


def audit(key):
    start()
    rows=panel(key)
    folder=OUT/key
    (folder/'suffix').mkdir(exist_ok=True)
    arms={k:read(folder/(k+'.json')) for k in ARMS}
    summary=read(folder/'report.json')
    jobs={}
    slots={k:{} for k in ARMS}
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('paused')
        acts,_=propose(r,p,i)
        for arm,rec in arms.items():
            slots[arm][i]=[]
            for text,saved in zip(acts[arm],rec['slots'][str(i)],strict=True):
                datum=candidate((i,r,p,''),text)
                if (datum and datum[0])!=saved:
                    raise ValueError('changed proposal')
                if not datum:
                    continue
                x=read(folder/'checks'/(saved+'.json'))
                if x['key']!=saved:
                    raise ValueError('wrong check')
                if x['first']['why']=='verified' and x['again']['why']=='verified':
                    jobs[saved]=(r,p,datum[-1])
                    slots[arm][i].append(saved)
    with LeanPool(max_workers=5) as pool:
        checks=dict(pool.map(lambda v:check(folder,v),jobs.items()))
    outcome={k:sorted(i for i,slate in v.items() if any(checks[t]=='verified' for t in slate))
             for k,v in slots.items()}
    base=controls(key)
    union=base.union(*outcome.values())
    report=dict(outcomes=Counter(checks.values()),sites=summary['sites'],winners=outcome,
                baseline=sorted(base),union=sorted(union))
    atomic(folder/'audit-suffix.json',json.dumps(report))
    print(report['outcomes'],len(union))
    if (len(union)!=summary['union'] or any(len(outcome[k])!=summary['arms'][k]['prefix'][-1] for k in ARMS)
        or set(checks.values())!={'verified'}):
        raise ValueError('investigate drift')


if __name__=='__main__':
    audit(sys.argv[1])
