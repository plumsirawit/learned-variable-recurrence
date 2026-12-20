"""E60. Compare recovered text against accessible declaration headers, never tests."""
from collections import Counter
import json
import re

from .control import start,atomic,blocked,SHARED
from .data import MATHLIB,norm,sha,split_of,overlap_index
from .dev import source_prefix
from .gv3_fetch import OUT,local
from .kimina import VALID
from .tau_order import HEADER


def pattern(stmt):
    return ' '.join(re.findall(r"[\w.']+|[^\s\w]",norm(stmt)))


def reference():
    # Restrict inspection to named declarations already assigned to development.
    data=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    from .control import ROOT
    if sha(data)!=json.loads((ROOT/'data_summary.json').read_bytes())['dev_sha']:
        raise ValueError('development drift')
    seen=set()
    headers=[]
    for row in map(json.loads,data.splitlines()):
        if blocked():
            raise SystemExit('paused')
        f,i=row['file'],row['decl_line']-1
        if split_of(f)!='dev' or not f.startswith('Mathlib/') or '..' in f:
            raise ValueError('unexpected input')
        if (f,i) in seen:
            continue
        seen.add((f,i))
        lines=(MATHLIB/f).read_text().splitlines(keepends=True)
        if source_prefix(lines,i,row['decl']) is None:
            continue
        txt=''.join(lines[i:i+12]).partition(':=')[0]
        m=HEADER.match(txt)
        if not m or m[1]!=row['decl']:
            continue
        headers.append(pattern(txt[m.end():]))
    mini=[pattern(p.read_text().split('theorem '+p.stem,1)[1].rsplit(':=',1)[0]) for p in VALID.glob('*.lean')]
    if len(mini)!=244:
        raise ValueError('reference count')
    return dict(development=headers,mini_valid=mini),len(seen)


def main():
    start()
    d=json.loads((OUT/'summary-0.json').read_bytes())
    flags=d['flags']
    docs=local('ATTRIBUTION.md').read_text()
    attrs=set(re.findall(r'(?m)^\| .(PALOMAR-[\d-]+v\d+). \|',docs))
    ref,n=reference()
    exact={k:set(v) for k,v in ref.items()}
    near={k:overlap_index([dict(goal=z) for z in v]) for k,v in ref.items()}
    groups={}
    tasks={}
    stats=[]
    copies=Counter()
    identifiers=set()
    eligible=set()
    for it in (1,2):
        x=json.loads((OUT/f'audit-{it}-0.json').read_bytes())
        vals=x['tasks']
        counts=Counter()
        for t,r in vals.items():
            if blocked():
                raise SystemExit('paused')
            g=r['group']
            groups.setdefault(g,set()).add(t)
            if r['source']=='palomar':
                m=re.search(r'PALOMAR-[\d-]+v\d+',r['key'])
                if not m or m[0] not in attrs:
                    raise ValueError('source not attributed')
                identifiers.add(m[0])
            if r['q']>6 or r['attempts'] not in (4,7,8) or r['q']>r['attempts']:
                raise ValueError('student counts')
            if g not in flags:
                eligible.add(t)
            for s in r['recovered']:
                text=pattern(s)
                tasks.setdefault(t,set()).add(text)
                copies[sha(text.encode())]+=1
                for k in ref:
                    if text in exact[k] or near[k](text):
                        flags.setdefault(g,[]).append(k+'-header')
            counts[(r['attempts'],r['q'])]+=1
        stats.append(dict(unfinished=sum(not r['complete'] for r in x['attempts']),
                          student={f'{a}/{b}':v for (b,a),v in counts.items()}))
    kept=set(groups)-set(flags)
    out=dict(reference={k:len(v) for k,v in ref.items()},dev_total=n,projects=len(identifiers),
             normalized=len(copies),collisions=sum(v>1 for v in copies.values()),groups=len(kept),
             tasks=sum(len(groups[g]) for g in kept),rounds=stats,
             extra_overlaps=sum(any(s.endswith('-header') for s in f) for f in flags.values()))
    print(out)
    atomic(OUT/'overlap.json',json.dumps(dict(out,flags=flags),indent=2))


if __name__=='__main__':
    main()
