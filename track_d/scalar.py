"""Independent port of the fixed scalar subset. Never use arbitrary source code."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import re
import time
from lean_corpus.common import identity
from lean_corpus.schema import read_tables
from .acquire_external import DEST
from .control import start,blocked,atomic
from .data import REV,sha
from .dev import _compile
from .external import HINT,scalar,TACTICS

OUT=DEST/'scalar'
# Generate the proof call from a fixed dictionary, never a raw proof string.
CALLS={s:s for s in TACTICS}
TOKEN=re.compile(r"[a-z][₀-₉0-9']{0,3}|[0-9]{1,7}|[ℝℚℤℕ()+*/=⟨⟩<>≤≥≠∧∨↔→{},:^\-]| ")


def task(name,expr,action):
    if not re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,100}',name) or action not in CALLS:
        raise ValueError('unsafe')
    accepted=scalar('theorem '+name+' '+expr+' := by',action)
    if not accepted or accepted!=(name,expr,action) or ''.join(TOKEN.findall(expr))!=expr:
        raise ValueError('invalid expression')
    return f'import Mathlib\ntheorem {name} {expr} := by\n  ',CALLS[action]


def study(label):
    folder=DEST/'survey-v2'/label
    rows=json.loads((folder/'scalar.json').read_text())
    if not rows:
        return
    tables=read_tables(folder)
    proofs={r['id']:r for r in tables['proofs']}
    problems={r['id']:r for r in tables['problems']}
    tasks={}
    for ident,pid,name,expr,tac in rows:
        proof,problem=proofs[ident],problems[pid]
        if (proof['problem_id']!=pid or proof['formal_proof'].split()!=['by',tac] or
            identity('proof',dict(problem=pid,term=proof['formal_proof']))!=ident or
            scalar(problem['formal_statement'],tac)!=(name,expr,tac)):
            raise ValueError('wrong source')
        tasks[ident]=(name,expr,tac)
    dest=OUT/label
    dest.mkdir(exist_ok=True,parents=True)
    def run(ident):
        if blocked():
            raise SystemExit('paused')
        name,expr,tac=tasks[ident]
        prefix,action=task(name,expr,tac)
        key=sha(json.dumps([ident,prefix,action,REV]).encode())
        path=dest/f'{ident}.json'
        if not path.exists():
            first=_compile(prefix,name,action,address_gib=32)
            again=None
            if first['why']=='verified':
                if blocked():
                    raise SystemExit('paused')
                again=_compile(prefix,name,action,address_gib=32)
            atomic(path,json.dumps(dict(key=key,first=first,again=again)))
        r=json.loads(path.read_text())
        if r['key']!=key:
            raise ValueError('stale check')
        ok=r['first']['why']=='verified' and (r['again'] or {}).get('why')=='verified'
        return ('verified' if ok else 'rejected'),tac,r['first']['seconds']+(r['again'] or {}).get('seconds',0.)
    t=time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=list(pool.map(run,tasks))
    stats=dict(n=len(result),counts=Counter(x for x,a,s in result),wall_s=time.monotonic()-t,
        wins=Counter(a for x,a,s in result if x=='verified'),summed_s=sum(s for x,a,s in result),
        port_mathlib=REV,lean='4.37.0-rc2')
    atomic(dest/'summary.json',json.dumps(stats,indent=2))
    print(label,stats)


if __name__=='__main__':
    start()
    for label in HINT:
        study(label)
