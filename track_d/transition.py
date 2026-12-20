"""Secondary E14 audit. Only ordinary remaining goals count as an open transition."""
from collections import Counter
from .lean_workers import LeanPool
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time

from lvr.leanlex import lex
from .capacity_panel import PANEL,roots
from .capacity_report import phase,read
from .cleanup import allowed
from .control import ROOT,atomic,blocked,start
from .data import sha
from .verify import LEAN,LIBS

CACHE=PANEL/'transitions-v1'


def mentions(name,tac):
    leaf=name.rsplit('.',1)[-1].strip('«»')
    return any(s.rsplit('.',1)[-1].strip('«»')==leaf for k,s in lex(tac) if k=='ID')


def classify(proc,line):
    if proc.returncode!=1 or proc.stderr.strip():
        return 'unexpected_exit'
    try:
        rows=[json.loads(s) for s in proc.stdout.splitlines()]
    except ValueError:
        return 'unstructured'
    errors=[m for m in rows if m.get('severity')=='error']
    if not errors or any(m.get('kind')!='Tactic.unsolvedGoals' or
                         m.get('pos',{}).get('line')!=line or '⊢' not in m.get('data','')
                         for m in errors):
        return 'other_error'
    if any('sorry' in m.get('data','') for m in rows):
        return 'admission_warning'
    return 'open'


def check(prefix,name,tac,*,with_goals=False,opener=None):
    if blocked():
        raise SystemExit('stopped')
    if not allowed(tac,name) or not prefix.endswith(':= by\n  '):
        raise ValueError('unapproved action')
    if mentions(name,tac):
        return 'self_name'
    with tempfile.NamedTemporaryFile('w',dir=ROOT,suffix='.lean') as f:
        if opener is not None:
            if not allowed(opener,name) or mentions(name,opener):
                raise ValueError('unsafe opener')
            f.write(prefix+opener+'\n  '+tac+'\n')
        else:
            f.write(prefix+tac+'\n')
        f.flush()
        try:
            p=subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1','--json',f.name],
                             env=dict(os.environ,LEAN_PATH=LIBS),capture_output=True,text=True,timeout=45)
        except subprocess.TimeoutExpired:
            return 'timeout'
    status=classify(p,prefix.count('\n'))
    if with_goals and status=='open':
        return [m['data'].removeprefix('unsolved goals\n')
                for line in p.stdout.splitlines() if (m:=json.loads(line))['severity']=='error']
    return status


def audit(tag,rows):
    _,records=phase(tag)
    jobs={}
    arms={}
    for i,((row,prefix),rec) in enumerate(zip(rows,records,strict=True)):
        for arm,j in rec['slots'].items():
            action=rec['checks'][j]
            status=action['diagnostic']['status']
            if status not in ('changed','unchanged'):
                continue
            tac=action['tac']
            key=sha(json.dumps([prefix,row['decl'],tac]).encode())
            jobs[key]=(prefix,row['decl'],tac)
            arms.setdefault(arm,[]).append((i,status,key))
    def work(key):
        dest=CACHE/(key+'.json')
        # Independent studies can request an identical action at the same site.
        with (CACHE/('.audit-'+key[:2]+'.lock')).open('ab') as slot:
            fcntl.flock(slot,fcntl.LOCK_EX)
            if not dest.exists():
                t=time.monotonic()
                outcome=check(*jobs[key])
                atomic(dest,json.dumps(dict(outcome=outcome,seconds=time.monotonic()-t)))
            return read(dest)['outcome']
    with LeanPool(max_workers=4) as pool:
        outcomes=dict(zip(jobs,pool.map(work,jobs),strict=True))
    result={arm:{str(i):dict(probe=status,audit=outcomes[k]) for i,status,k in lst}
            for arm,lst in arms.items()}
    atomic(CACHE/(tag+'.json'),json.dumps(result))
    print(tag,len(jobs),Counter(outcomes.values()),flush=True)


if __name__=='__main__':
    start()
    if sys.argv[1:]==['test']:
        test='theorem step (p : Prop) : p ∧ p := by\n  '
        assert check(test,'step','constructor')=='open'
        assert check(test,'step','apply missingName')=='other_error'
        assert check(test,'step','simp [Foo.step]')=='self_name'
        assert check(test,'step','skip')=='open'
        assert not mentions('Foo.x','simp [x1]')
        print('passed')
    else:
        rows=roots()
        assert read(PANEL/'sites.json')==[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()))
                                          for r,p in rows]
        CACHE.mkdir(exist_ok=True)
        for tag in sys.argv[1:]:
            audit(tag,rows)
