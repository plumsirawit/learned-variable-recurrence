"""E45. Measure available identifier supervision before committing to another fit."""
from collections import Counter
from itertools import zip_longest
import json
from .capacity_metrics import identifiers,arguments
from .chars import read as alphabet
from .cleanup import allowed
from .control import ROOT,start,blocked,atomic
from .data import sha
from .group_supply import SOURCE
from .kernel_actions import TRAINING
from .kernel_selector import candidates,vector,ordering,OUT as FIT
from .local_retrieval import HEADER
from .local_supply import eligible,HUMAN,INV,V2,load,prefix,OUT as POOL
from .premise_groups import exact
from .restarts import digest
from .supply_confirm import prompt,exclusions,MARKER
from .transition import mentions

OUT=ROOT/'visible-names'
ARMS=('recent','exact','kernel','mixed')


def visible(alpha,g):
    seq=alpha.encode(g)[-384:]
    for i in range(4):
        try:
            return alpha.decode(seq[i:])
        except UnicodeDecodeError:
            pass
    raise ValueError('invalid goal encoding')


def insert(alpha,g,ordered,decl):
    room=min(128,384-len(alpha.encode(g)))
    if room<5:
        return '',[]
    names=[]
    text=''
    for n in ordered:
        if not n or n in names:
            continue
        action=f'simp [{n}]'
        if not allowed(action,decl) or mentions(decl,action) or MARKER.search(n):
            continue
        candidate='['+' '.join(names+[n])+']\n'
        if len(alpha.encode(candidate))<=room:
            text=candidate
            names.append(n)
        if len(names)>=8:
            break
    if text and len(alpha.encode(text+g))>384:
        raise ValueError('context truncation')
    return text,names


def contexts(alpha,goal,decl,line,p,models):
    lines=p.splitlines(keepends=True)
    if not 0<line<=len(lines) or not lines[line-1].startswith(('theorem '+decl,'lemma '+decl)):
        raise ValueError('wrong prefix')
    past=''.join(lines[:line-1])
    recent=list(dict.fromkeys(reversed([m[1] for m in HEADER.finditer(past)])))
    names=exact(goal,recent)
    entries=list(candidates(past))
    x=[vector(goal,e,j) for j,e in enumerate(entries)]
    kernel=[entries[k][0] for k in ordering(x,'full',models)]
    mixed=[n for group in zip_longest(names,kernel,recent) for n in group if n]
    return {k:insert(alpha,goal,v,decl) for k,v in zip(ARMS,(recent,names,kernel,mixed),strict=True)}


def prepare():
    start()
    OUT.mkdir(exist_ok=True)
    rows=load(HUMAN/'sources.json',INV)
    eligible(rows)
    a=alphabet()
    forbidden=exclusions(a)
    models=load(FIT/'training.json',TRAINING)['models']
    audit=load(POOL/'audit-16384.json')
    history=[load(POOL/f'{i}.json') for i in range(len(rows))]
    if digest(history)!=SOURCE or audit['source']!=SOURCE:
        raise ValueError('inventory changed')
    pairs=load(POOL/'pairs-16384.json',audit['pairs'])
    pos={item['i']:{n for j in item['pos'] for n in arguments(history[item['i']]['actions'][j])} for item in pairs}
    manifest=load(ROOT/'data-v2/trace_manifest.json',V2)
    human=set(map(tuple,load(ROOT/'data-v2/pairs.json',manifest['pairs_sha256'])))
    stats=Counter()
    counts={k:Counter() for k in ARMS}
    data=[]
    seen=set()
    for i,(r,h) in enumerate(zip(rows,history,strict=True)):
        if blocked():
            raise SystemExit('stopped')
        if h['source']!=digest(r):
            raise ValueError('row drift')
        if h['status']!='ready':
            stats['source']+=1
            continue
        goal,action,decl=r['goal'],r['action'],r['decl']
        key=prompt(a,goal)
        if (key in forbidden or key in seen or (goal,action) not in human or a.example(goal,action) is None
            or MARKER.search(' '.join([r['file'],decl,goal,action,*h['actions']]))):
            stats['excluded']+=1
            continue
        seen.add(key)
        ctx=contexts(a,goal,decl,r['line'],prefix(r),models)
        args=set(arguments(action))
        absent=args-set(identifiers(visible(a,goal)))
        stats['sites']+=1
        stats['human_arguments']+=bool(args)
        stats['missing']+=bool(absent)
        stats['missing_names']+=len(absent)
        stats['paired']+=i in pos
        stats['long']+=len(a.encode(goal))>=384
        stats['goal_positions']+=len(key)
        for k,(text,ns) in ctx.items():
            c=counts[k]
            c['list']+=bool(text)
            c['positions']+=len(a.encode(text))
            c['names']+=len(ns)
            c['human']+=bool(args.intersection(ns))
            c['any']+=bool(absent.intersection(ns))
            c['all']+=bool(absent and absent.issubset(ns))
            c['hit_names']+=len(absent.intersection(ns))
            c['paired_hit']+=i in pos and bool(pos[i].intersection(ns))
        data.append(dict(i=i,contexts={k:v[0] for k,v in ctx.items()}))
        if i%2048==0:
            print(i,stats,flush=True)
    txt=json.dumps(data)
    summary=dict(source=SOURCE,inventory=INV,v2=V2,training=TRAINING,stats=stats,arms=counts,sha256=sha(txt.encode()))
    atomic(OUT/'inputs.json',txt)
    atomic(OUT/'summary.json',json.dumps(summary,indent=2))
    print(summary,flush=True)


if __name__=='__main__':
    prepare()
