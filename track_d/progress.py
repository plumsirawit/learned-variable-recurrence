"""Diagnostic Lean actions in rollback state. Never award proofs in the instrumented module."""
import json
import os
import re
import subprocess
import tempfile
import time

from .cleanup import allowed
from .control import ROOT, start, blocked
from .verify import LEAN, LIBS

PROBE=ROOT/'capacity/lean'
MODULE=re.compile(r'(?m)^module[ \t]*$')


def run(prefix,name,actions):
    if blocked():
        raise SystemExit('stopped')
    if 'trackDProbe' in prefix or not prefix.endswith(':= by\n  '):
        raise ValueError('unexpected prefix')
    header=MODULE.search(prefix)
    if header:
        prefix=prefix[:header.end()]+'\npublic meta import TrackDProbe'+prefix[header.end():]
    else:
        prefix='import TrackDProbe\n'+prefix
    flags=[allowed(t,name) for t in actions]
    body=json.dumps(list(zip(actions,flags)),ensure_ascii=True)
    code=prefix+'trackDProbe '+json.dumps(body)+'\n'
    t=time.monotonic()
    with tempfile.NamedTemporaryFile('w',dir=ROOT,suffix='.lean') as f:
        f.write(code)
        f.flush()
        try:
            proc=subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1',f.name],
                                env=dict(os.environ,LEAN_PATH=str(PROBE)+os.pathsep+LIBS),
                                capture_output=True,text=True,timeout=75)
            log=proc.stdout+proc.stderr
        except subprocess.TimeoutExpired:
            return dict(status='timeout',seconds=time.monotonic()-t)
    markers=re.findall(r'^TRACK_D_RESULT (.*)$',log,re.M)
    if len(markers)!=1 or 'Track D diagnostic finished' not in log or proc.returncode!=1:
        return dict(status='probe_failed',tail=log[-700:],seconds=time.monotonic()-t)
    records=json.loads(markers[0])
    if len(records)!=len(actions):
        raise ValueError('incomplete slate')
    for ok,record in zip(flags,records):
        if not ok and record['status'] not in ('parsed_only','parse_error','error','internal'):
            raise ValueError('unsafe action evaluated')
    return dict(status='ok',rows=records,seconds=time.monotonic()-t)


if __name__=='__main__':
    start()
    test='module\nimport Mathlib\ntheorem sample (a : Nat) : a + 0 = a := by\n  '
    res=run(test,'sample',['rfl','skip','apply missingName','simp [','exact True.intro','sorry','rfl',
                            'sorry\n#eval 123','\"\n#eval 17'])
    print(res)
    if res['status']!='ok' or [r['status'] for r in res['rows'][:7]]!=[
            'closed','unchanged','error','parse_error','error','parsed_only','closed']:
        raise ValueError('failed rollback or syntax test')
    res=run('import Mathlib\ntheorem step : True ∧ True := by\n  ','step',['constructor','trivial'])
    print(res)
    if res['rows'][0]['status']!='changed' or res['rows'][0]['goals']!=2:
        raise ValueError('failed state transition test')
