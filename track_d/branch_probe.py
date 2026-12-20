"""E55. Amortize prefix loading across candidate actions at a single state."""
import json
import os
import re
import subprocess
import tempfile
import time

from .control import ROOT,blocked,start
from .progress import MODULE
from .search_lean import FINISH,script
from .verify import LEAN,LIBS

OUT=ROOT/'branching'


def code(prefix,name,path,actions):
    if ('trackDBranch' in prefix or not prefix.endswith(':= by\n  ') or not 1<=len(actions)<=16):
        raise ValueError('unexpected prefix or slate')
    for t in actions:
        script(name,path+[t])
    header=MODULE.search(prefix)
    if header:
        prefix=prefix[:header.end()]+'\npublic meta import TrackDBranch'+prefix[header.end():]
    else:
        prefix='import TrackDBranch\n'+prefix
    if path:
        prefix+=script(name,path)+'\n  '
    body=json.dumps([FINISH.strip(),actions],ensure_ascii=True)
    return prefix+'trackDBranch '+json.dumps(body)+'\n'


def run(prefix,name,path,actions):
    if blocked():
        raise SystemExit('stopped')
    source=code(prefix,name,path,actions)
    begin=time.monotonic()
    with tempfile.NamedTemporaryFile('w',dir=ROOT,suffix='.lean') as f:
        f.write(source)
        f.flush()
        try:
            proc=subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1',f.name],
                                env=dict(os.environ,LEAN_PATH=str(OUT/'lean')+os.pathsep+LIBS),
                                capture_output=True,text=True,timeout=75)
        except subprocess.TimeoutExpired:
            return dict(status='timeout',seconds=time.monotonic()-begin)
    log=proc.stdout+proc.stderr
    markers=re.findall(r'^TRACK_D_BRANCH (.*)$',log,re.M)
    elapsed=time.monotonic()-begin
    if len(markers)!=1 or 'Track D branching finished' not in log or proc.returncode!=1:
        return dict(status='probe_failed',tail=log[-700:],seconds=elapsed)
    records=json.loads(markers[0])
    if len(records)!=len(actions):
        raise ValueError('incomplete slate')
    return dict(status='ok',rows=records,seconds=elapsed)


if __name__=='__main__':
    start()
    src='module\nimport Mathlib\ntheorem demo (g : Prop) (h : g) : g := by\n  '
    res=run(src,'demo',[],['exact h','apply missingName','skip','exact h'])
    print(res)
    assert [r['status'] for r in res['rows']]==['closed','error','closed','closed']
    src='import Mathlib\ntheorem demo (g h : Prop) : g ∧ h := by\n  '
    for path in ([],['constructor']):
        res=run(src,'demo',path,['skip','constructor','skip'])
        print(res)
        assert res['rows'][0]['goal']==res['rows'][2]['goal'] and res['rows'][0]['status']=='open'
