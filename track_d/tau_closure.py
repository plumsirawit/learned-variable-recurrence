"""E38. Screen pinned Tau Order transitive closures, local text only."""
from collections import Counter
import json
import re
from .control import ROOT,SHARED,atomic,start,blocked
from .data import sha,overlap_index
from .tau_order import OUT,DEST,LICENSE,REV,REPO,IMPORT,EXCLUDE,uncomment
from .tau_screen import extract
from .valid import files

INVENTORY='5bc274383fd7088895e09d6690a181299a88f4bb6c2dfc580d4c406e5f581a08'
HERE=DEST.parent/'tau-closure'
SAFE=re.compile(r'TauCeti/Order/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean')


def visit(key,entries):
    order=[]
    stack=set()
    def walk(name):
        if name in order:
            return
        if name in stack or name not in entries:
            raise ValueError('missing or circular dependency')
        stack.add(name)
        for child in entries[name]['tau']:
            walk(child)
        stack.remove(name)
        order.append(name)
    walk(key)
    return order


def get(r):
    if not SAFE.fullmatch(r['path']) or not re.fullmatch(r'[a-f0-9]{40}',r['blob']):
        raise ValueError('unsafe path')
    b=(OUT/(r['blob']+'.blob')).read_bytes()
    if sha(b)!=r['sha256']:
        raise ValueError('source identity')
    return b.decode()


def screen():
    start()
    raw=(DEST/'inventory.json').read_bytes()
    if sha(raw)!=INVENTORY:
        raise ValueError('different inventory')
    meta=json.loads(raw)
    if (meta['license'],meta['repo'],meta['rev'])!=(LICENSE,REPO,REV):
        raise ValueError('pinned source')
    src=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(src)!=json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
        raise ValueError('dev changed')
    paths=files()
    dev=list(map(json.loads,src.splitlines()))
    mini=[dict(goal=p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in paths]
    near=overlap_index(dev+mini)
    labels={r['decl'] for r in dev}|{p.stem for p in paths}
    entries={}
    flags=Counter()
    roots=[]
    seen=set()
    for r in meta['files']:
        if blocked():
            raise SystemExit('paused')
        if r['flags'] or not SAFE.fullmatch(r['path']) or EXCLUDE.search(r['path']):
            continue
        key=r['path'][:-5].replace('/','.')
        if r['tau']:
            roots.append(key)
        text=get(r)
        if IMPORT.findall(uncomment(text))!=r['imports'] or EXCLUDE.search(text):
            raise ValueError('inventory drift')
        names=extract(text)
        if isinstance(names,str):
            flags[names]+=1
            continue
        if len(names)!=len(r['headers']) or any(k in labels or k.split('.')[-1] in labels or near(v)
                                             for k,v in names.items()):
            flags['overlap']+=1
            continue
        hashes=[sha(v.encode()) for v in names.values()]
        if seen.intersection(hashes) or len(set(hashes))!=len(names):
            flags['duplicate']+=1
            continue
        seen.update(hashes)
        entries[key]={**r,'names':list(names),'statements':hashes}
    plans={}
    for key in roots:
        if key not in entries:
            flags['target_screened_out']+=1
            continue
        try:
            order=visit(key,entries)
        except ValueError:
            flags['dependency_unavailable']+=1
            continue
        if len(order)>12 or sum(entries[x]['bytes'] for x in order)>250000:
            flags['cost']+=1
            continue
        plans[key]=order
    used=sorted(set(x for order in plans.values() for x in order))
    summary=dict(inventory=INVENTORY,rev=REV,license=LICENSE,counts=flags,
                 candidates=len(roots),entries={k:entries[k] for k in used},plans=plans)
    HERE.mkdir(exist_ok=True)
    text=json.dumps(summary,indent=2)
    atomic(HERE/'screen.json',text)
    print(flags,len(roots),len(plans),len(used),sum(len(entries[x]['names']) for x in plans))
    print(sha(text.encode()),Counter(map(len,plans.values())))


if __name__=='__main__':
    screen()
