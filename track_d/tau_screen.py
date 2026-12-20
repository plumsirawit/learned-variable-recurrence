"""E26 local port preflight. Text only."""
from collections import Counter
import json
import re

from .control import ROOT, SHARED, atomic, start, blocked
from .data import sha, overlap_index, norm
from .tau_order import DEST, OUT, REV, REPO, LICENSE, HEADER, inventory, uncomment, tree
from .valid import files

NAME=r"[a-zA-Z_][a-zA-Z0-9_']*(?:\.[a-zA-Z_][a-zA-Z0-9_']*)*"
SCOPE=re.compile(r'(?m)^(?:(?:public|private|noncomputable|meta)[ \t]+)*(namespace|section|end)(?:[ \t]+('+NAME+r'))?[ \t]*$')
FORMS=re.compile(r'\b(?:syntax|macro_rules|elab_rules|attribute|simproc|register_option|declare_syntax_cat|builtin|set_option|implementation|export|private|notation|infix|prefix|postfix|command|instance_extension)\b|\x60|#(?:eval|check|print)|@[ \t]*\[[^\]]*\b(?:extern|macro|tactic|command|implemented_by)\b')


def extract(text):
    clean=uncomment(text)
    if not clean or FORMS.search(clean):
        return 'restricted_form'
    scopes=list(SCOPE.finditer(clean))
    if len(scopes)!=len(re.findall(r'(?m)^[ \t]*(?:(?:public|private|noncomputable|meta)[ \t]+)*(?:namespace|section|end)\b',clean)):
        return 'scope'
    seq=sorted(scopes+list(HEADER.finditer(clean)),key=lambda m:m.start())
    stack=[]
    names={}
    for m in seq:
        if m.re==SCOPE:
            kind,label=m.groups()
            if kind=='end':
                if not stack or label and label!=stack[-1][1]:
                    return 'scope'
                stack.pop()
            else:
                if kind=='namespace' and label is None:
                    return 'scope'
                stack.append((kind,label))
            continue
        name=m[1]
        if not re.fullmatch(NAME,name) or name.startswith('_'):
            return 'name'
        scoped='.'.join([s for kind,s in stack if kind=='namespace']+[name])
        if scoped in names:
            return 'name'
        stmt,sep,_=clean[m.end():].partition(':=')
        if not sep or not stmt.strip() or len(stmt)>4096 or re.search(r'\b(?:theorem|lemma|def|end|where)\b',stmt):
            return 'statement'
        if any(stmt.count(a)!=stmt.count(b) for a,b in ('()','[]','{}','⦃⦄')):
            return 'statement'
        names[scoped]=norm(stmt)
    if any(k=='namespace' or label for k,label in stack):
        return 'unclosed'
    return names or 'empty'


def main():
    start()
    raw=(DEST/'inventory.json').read_bytes()
    info=json.loads(raw)
    root=tree(REV)
    tree_id=tree(root['TauCeti']['sha'])['Order']['sha']
    if (info['rev'],info['repo'],info['license'],info['tree'])!=(REV,REPO,LICENSE,tree_id):
        raise ValueError('untrusted metadata')
    obj=tree(tree_id,True)
    src=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(src)!=json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
        raise ValueError('dev drift')
    paths=files()
    mini=[dict(goal=p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in paths]
    dev=list(map(json.loads,src.splitlines()))
    near=overlap_index(dev+mini)
    labels={r['decl'] for r in dev}|{p.stem for p in paths}
    prior={r['sha256'] for r in json.loads((OUT/'summary.json').read_text())['files']}
    rows=[]
    stats=Counter()
    seen=set()
    for r in info['files']:
        if blocked():
            raise SystemExit('stopped')
        if inventory(r['path'],obj[r['path'].removeprefix('TauCeti/Order/')])!=r:
            raise ValueError('source identity')
        if r['flags'] or r['tau'] or r['sha256'] in prior:
            stats['inventory_flags' if r['flags'] else 'dependency' if r['tau'] else 'prior']+=1
            continue
        names=extract((OUT/(r['blob']+'.blob')).read_text())
        if isinstance(names,str):
            stats[names]+=1
            continue
        if len(names)!=len(r['headers']):
            raise ValueError('missing theorem')
        if any(k in labels or k.split('.')[-1] in labels or near(s) for k,s in names.items()):
            stats['overlap']+=1
            continue
        hashed=[sha(s.encode()) for s in names.values()]
        if seen.intersection(hashed) or len(set(hashed))!=len(names):
            stats['duplicate']+=1
            continue
        seen.update(hashed)
        stats['screened']+=1
        rows.append(dict(path=r['path'],blob=r['blob'],sha256=r['sha256'],names=list(names),statements=hashed,chars=r['chars']))
    rows.sort(key=lambda r:sha(('E26/'+r['path']).encode()))
    data=dict(inventory=sha(json.dumps(info['files'],sort_keys=True).encode()),screen=stats,theorems=len(seen),chars=sum(r['chars'] for r in rows),rows=rows)
    print(stats,len(seen),data['chars'])
    atomic(DEST/'screen.json',json.dumps(data,indent=2))
    print(sha((DEST/'screen.json').read_bytes()))


if __name__=='__main__':
    main()
