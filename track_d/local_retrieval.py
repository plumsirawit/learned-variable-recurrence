"""E33. Same-file retrieval strictly before the target, independent of its proof."""
from collections import Counter
import json
import math
import re
import sys

from lvr.leanlex import lex
from .control import ROOT,atomic,start,blocked
from .data import sha
from .dev import IDENT
from .joint_eval import support as original
from .names import simp
from .prospective import choose
from .restarts import candidate,study,verify,read,digest
from .restart_report import matched,score,winners
from .paired_reports import compare

OUT=ROOT/'local-retrieval'
ARMS=('goal','recent','ranked')
HEADER=re.compile(r"(?m)^[ \t]*(?:@\[[^\n]*?\]\s*)?(?:(?:noncomputable|protected|private|public)\s+)*(?:theorem|lemma|def|abbrev)\s+("+IDENT+r")(?=[\s:({\[])")
IGNORE=set('()[]{},.:⦃⦄')


def features(text):
    return {v for k,v in lex(text) if (k=='ID' and len(v)>1) or k=='NUM' or (k=='SYM' and v not in IGNORE)}


def rank(goal,past):
    by_name={}
    matches=list(HEADER.finditer(past))
    for n,m in enumerate(matches):
        end=matches[n+1].start() if n+1<len(matches) else len(past)
        source=past[m.start(1):min(end,m.start(1)+1024)].partition(':=')[0]
        by_name[m[1]]=(n,features(source))
    query=features(goal.rsplit('⊢',1)[-1])
    doc=Counter(v for _,s in by_name.values() for v in s)
    weights={v:1+math.log((1+len(by_name))/(1+doc[v])) for v in set(doc)|query}
    def mass(items):
        return math.fsum(weights[k] for k in sorted(items))
    def score_name(name):
        n,s=by_name[name]
        return mass(query&s)/(mass(query|s) or 1),n
    return (sorted(by_name,key=lambda k:by_name[k][0],reverse=True),
            sorted(by_name,key=score_name,reverse=True))


def propose(r,p,i):
    lines=p.splitlines(keepends=True)
    cutoff=r['decl_line']-1
    if not 0<=cutoff<len(lines) or not lines[cutoff].startswith(('theorem '+r['decl'],'lemma '+r['decl'])):
        raise ValueError('target boundary')
    a,b=rank(r['goal'],''.join(lines[:cutoff]))
    def names(xs):
        return ([f'simp [{x}]' for x in xs[:8]]+['']*8)[:8]
    return dict(goal=[t for t,n in simp(r,i)],recent=names(a),ranked=names(b)),a


def panel(key):
    if key=='main':
        return original()
    if key=='additional':
        return choose(quiet=True)
    raise ValueError('unknown panel')


def replay(key):
    start()
    rows=panel(key)
    folder=OUT/key
    tasks={str(i):(i,r,p,'') for i,(r,p) in enumerate(rows)}
    manifest=[digest(r,p) for r,p in rows]
    props={}
    names=[]
    for i,(r,p) in enumerate(rows):
        if blocked():
            raise SystemExit('stopped')
        props[str(i)],prior=propose(r,p,i)
        names.append(prior)
    policies={}
    for arm in ARMS:
        actions={k:d[arm] for k,d in props.items()}
        path=folder/(arm+'.json')
        if not path.exists():
            study(arm,tasks,actions,folder,panels=[digest(manifest)])
        rec=read(path)
        if rec['panels']!=[digest(manifest)] or rec['actions']!=digest(actions) or rec['tag']!=arm:
            raise ValueError('changed proposals')
        policies[arm]={}
        for k,task in tasks.items():
            if blocked():
                raise SystemExit('paused')
            batch=[]
            for text,saved in zip(actions[k],rec['slots'][k],strict=True):
                data=candidate(task,text)
                if (data and data[0])!=saved:
                    raise ValueError('changed script')
                if data and not (folder/'checks'/(saved+'.json')).exists():
                    raise ValueError('missing record')
                batch.append((saved,verify(data,folder)) if data else None)
            policies[arm][int(k)]=batch
    # Only read the development reference analysis once all attempts are fixed.
    from .action_support import controls
    from .capacity_report import phase,extract
    from .capacity_metrics import arguments
    base=controls(key)
    sites={i:r for i,(r,p) in enumerate(rows)}
    _,records=phase('support-'+key)
    absent=extract(records,'absent')
    summary=dict(panel=key,sites=digest(manifest),prior=sum(map(len,names)),empty=sum(not n for n in names),
                 base=len(base),arms={},pairs={},oracle=Counter())
    for i,x in enumerate(absent):
        if i in base or not any(x.get(k,{}).get('verified') for k in ('direct','post')):
            continue
        ids=set(arguments(x['tac']))
        c=summary['oracle']
        c['extra']+=1
        c['available']+=bool(ids&set(names[i]))
        for arm in ARMS:
            values=set().union(*(set(arguments(t)) for t in props[str(i)][arm]))
            c[arm]+=bool(ids&values)
    union=base|winners(policies['goal'])
    for arm,policy in policies.items():
        summary['arms'][arm]=dict(score(policy,base),beyond_goal=len(winners(policy)-union))
    for x,y in [('ranked','recent'),('ranked','goal'),('recent','goal')]:
        a,b=policies[x],policies[y]
        summary['pairs'][x+' vs '+y]=dict(slots=compare(sites,winners(a),winners(b)),calls=matched(a,b,sites,base))
    summary['union']=len(union.union(*(winners(p) for p in policies.values())))
    atomic(folder/'report.json',json.dumps(summary,indent=2))
    print(summary)


if __name__=='__main__':
    replay(sys.argv[1])
