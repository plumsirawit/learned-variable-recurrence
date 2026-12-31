"""E26. Reconcile fresh port receipts and measure additional screened source."""
from collections import Counter
import json
import re
import torch

from .chars import read
from .control import ROOT, atomic, start, blocked
from .data import norm,sha
from .tau_order import DEST, OUT, uncomment, HEADER
from .tau_screen import extract
from .train import END
from .verify import AXIOMS


def checked(r,a,b):
    if a['receipt']==b['receipt'] or a['blob']!=r['blob'] or b['blob']!=r['blob']:
        raise ValueError('duplicate receipts or different files')
    for attempt,rec in enumerate([a,b],1):
        v=json.loads((DEST/(rec['receipt']+'.json')).read_text())
        if v['attempt']!=attempt or v['original_sha']!=r['sha256'] or v['key']!=rec['receipt']:
            raise ValueError('attribution drift')
        if not rec['valid'] or v['rc'] or 'sorry' in v['log']:
            return False
        for name in r['names']:
            q=re.findall(r"^'"+re.escape(name)+r"' (?:does not depend on any axioms|depends on axioms: \[([^\]]+)\])[ \t]*$",v['log'],re.M)
            if len(q)!=1 or q[0] and not {v.strip() for v in q[0].split(',')}<=AXIOMS:
                raise ValueError('unexpected axiom report')
    return True


def main():
    start()
    screen=(DEST/'screen.json').read_bytes()
    rows=json.loads(screen)['rows']
    def run(k):
        return json.loads((DEST/(k+'.json')).read_text())['rows']
    result=[]
    c=read()
    for r,a,b in zip(rows,run('pair')+run('rest'),run('six')+run('confirm'),strict=True):
        if not checked(r,a,b):
            continue
        txt=(OUT/(r['blob']+'.blob')).read_bytes()
        if sha(txt)!=r['sha256']:
            raise ValueError('source drift')
        code='\n'.join(line.rstrip() for line in uncomment(txt.decode()).splitlines()
                       if line.strip() and not re.match(r'^(?:(?:public|private) )?(?:import|module)\b',line))
        result.append((r['blob'],extract(txt.decode()),code,len(c.encode(code))+1))
    statements={s for _,names,_,_ in result for s in names.values()}
    chunks=Counter()
    for _,_,code,_ in result:
        flat=norm(code)
        chunks.update(flat[i:i+64] for i in range(0,len(flat)-63,64))
    meta=json.loads((ROOT/'rich/summary.json').read_text())
    path=ROOT/'rich/pools.pt'
    if sha(path.read_bytes())!=meta['pools_sha'] or sha((ROOT/'alphabet.json').read_bytes())!=meta['alphabet']:
        raise ValueError('training stream drift')
    ids=torch.load(path,map_location='cpu',weights_only=True)['lang'].tolist()
    common=set()
    repeated=set()
    pos=n=0
    for i,x in enumerate(ids):
        if x!=END:
            continue
        if n%1000==0 and blocked():
            raise SystemExit('paused')
        text=c.decode(ids[pos:i])
        pos=i+1
        n+=1
        m=HEADER.match(text)
        if not m:
            raise ValueError('header drift')
        stmt=norm(text[m.end():].partition(':=')[0])
        if stmt in statements:
            common.add(stmt)
        s=norm(text)
        repeated.update(v for j in range(len(s)-63) if (v:=s[j:j+64]) in chunks)
    summary=dict(screen=sha(screen),mathlib=meta['pools_sha'],train_complete=n,tail=len(ids)-pos,
                 modules=len(result),theorems=len(statements),code_positions=sum(row[-1] for row in result),
                 aligned_spans=chunks.total(),distinct=len(chunks),in_mathlib=len(repeated),same_statements=len(common))
    print(summary)
    atomic(DEST/'yield.json',json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
