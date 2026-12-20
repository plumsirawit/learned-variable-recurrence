"""E32. Diagnostic human actions on development roots only."""
from collections import Counter
import json
import re
import sys

from .capacity_metrics import reference,arguments
from .capacity_panel import PANEL,FIXED,study,unbalanced
from .capacity_report import phase,extract,read,summarize
from .chars import read as alphabet
from .cleanup import allowed,POST
from .context_audit import visible
from .control import start,atomic,ROOT,blocked
from .data import sha
from .dev import IDENT
from .joint_eval import support as original
from .progress_report import support
from .prospective import choose,OUT as MORE
from .prospective_report import proof
from .replication_report import interval
from .transition import mentions,audit,CACHE

OUT=ROOT/'action-support'
ARMS=('human','long','all','visible','absent')


def propose(alpha,row,action):
    goal=alpha.encode(row['goal'])
    names=visible(alpha,goal[-384:])
    ids=[k for k in arguments(action) if re.fullmatch(IDENT,k)][:4]
    def checked(t,cap=True):
        if (not allowed(t,row['decl']) or mentions(row['decl'],t) or
            (cap and len(alpha.encode(t))>127)):
            return ''
        return t
    def simp(items):
        return checked('simp ['+', '.join(items)+']') if items else ''
    props={'human':checked(action),'long':checked(action,False),'all':simp(ids),
           'visible':simp([k for k in ids if k in names]),
           'absent':simp([k for k in ids if k not in names])}
    info=dict(truncated=len(goal)>384,overlength=len(alpha.encode(action))>127,
              unsupported=not allowed(action,row['decl']),mention=mentions(row['decl'],action),
              with_ids=bool(ids),missing=any(k not in names for k in ids))
    return props,info


def controls(panel):
    tag='controls' if panel=='main' else 'prospective-controls'
    _,records=phase(tag)
    skip=PANEL if panel=='main' else MORE
    base={i for i in range(512) if proof(read(skip/f'finisher/{i}.json'))}
    base.update(*[summarize(extract(records,k))[1]['combined'] for k in FIXED])
    if len(base)!={'main':74,'additional':75}[panel]:
        raise ValueError('control drift')
    return base


def run(panel):
    start()
    if panel not in ('main','additional'):
        raise ValueError('unknown panel')
    rows=original() if panel=='main' else choose(quiet=True)
    base=controls(panel)
    tag='support-'+panel
    alpha=alphabet()
    cases=reference(rows)
    slates=[]
    stats=Counter()
    for (r,_),action in zip(rows,cases,strict=True):
        if blocked():
            raise SystemExit('stopped')
        slate,info=propose(alpha,r,action)
        info.update(unbalanced=unbalanced(r))
        stats.update(info)
        slates.append(slate)
    if not (PANEL/tag/'summary.json').exists():
        study(rows,tag,slates)
    _,records=phase(tag)
    for (row,prefix),s,r in zip(rows,slates,records,strict=True):
        if (r['key']!=sha(json.dumps([row,prefix,s,POST]).encode()) or
            {k:r['checks'][j]['tac'] for k,j in r['slots'].items()}!=s):
            raise ValueError('stale reference action')
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,rows)
    audits=read(CACHE/(tag+'.json'))
    report=dict(panel=panel,refs_sha=sha(json.dumps(cases).encode()),stats=stats,controls=len(base),
                probes=Counter(r['probe']['status'] for r in records),arms={},pairs={})
    events={}
    sites={i:r for i,(r,p) in enumerate(rows)}
    for key in ARMS:
        raw,_=summarize(extract(records,key))
        info,e=support(records,key,audits)
        e['extra']=e['combined']-base
        e['new_direct']=e['direct']-base
        events[key]=e
        report['arms'][key]=dict(eligible=sum(bool(s[key]) for s in slates),raw=raw,audit=info,
                                  counts={k:len(v) for k,v in e.items()})
    if not events['human']['combined']<=events['long']['combined']:
        raise ValueError('support changed')
    for x,y in [('long','human'),('all','visible'),('absent','visible'),('all','human')]:
        delta={}
        for k in ('combined','extra','applicable'):
            a,b=events[x][k],events[y][k]
            delta[k]=dict(gained=len(a-b),lost=len(b-a),interval=interval(sites,a,b))
        report['pairs'][x+' vs '+y]=delta
    OUT.mkdir(exist_ok=True)
    atomic(OUT/(panel+'.json'),json.dumps(report,indent=2))


if __name__=='__main__':
    run(sys.argv[1])
