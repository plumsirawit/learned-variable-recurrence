"""E47. Replay each path in a fresh prefix and cold-certify terminal scripts."""
import json
import os
import subprocess
import tempfile
import time

from .cleanup import POST,allowed
from .control import ROOT,atomic,blocked
from .dev import _compile
from .local_audit import rename
from .restarts import digest,read
from .transition import classify,mentions
from .verify import LEAN,LIBS

OUT=ROOT/'integrated'
FINISH=POST+' | skip'
VERSION='prefix-1'


def script(name,actions):
    if not 1<=len(actions)<=4 or any(not allowed(a,name) or mentions(name,a) for a in actions):
        raise ValueError('unsafe path')
    return '\n  '.join(a+FINISH for a in actions)


def probe(prefix,body):
    if blocked():
        raise SystemExit('paused')
    if not prefix.endswith(':= by\n  '):
        raise ValueError('wrong boundary')
    with tempfile.NamedTemporaryFile('w',dir=ROOT,suffix='.lean') as f:
        f.write(prefix+body+'\n')
        f.flush()
        try:
            proc=subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1','--json',f.name],
                                env=dict(os.environ,LEAN_PATH=LIBS),capture_output=True,text=True,timeout=45)
        except subprocess.TimeoutExpired:
            return 'timeout',''
    if proc.returncode==0:
        if proc.stderr.strip() or 'sorry' in proc.stdout:
            return 'uncertified',''
        return 'closed',''
    status=classify(proc,prefix.count('\n'))
    if status!='open':
        return status,''
    goals=[m['data'].removeprefix('unsolved goals\n')
           for line in proc.stdout.splitlines() if (m:=json.loads(line))['severity']=='error']
    text='\n\n'.join(goals).strip()
    if not text or len(text)>16384:
        return 'oversize',''
    return 'open',text


def request(row,prefix,path):
    body=script(row['decl'],path)
    return digest(VERSION,prefix,row['decl'],body),row,prefix,body


def run(job,folder=OUT):
    if blocked():
        raise SystemExit('paused')
    key,r,p,body=job
    target=folder/'checks'/(key+'.json')
    if not target.exists():
        begin=time.monotonic()
        why,goal=probe(p,body)
        sec=time.monotonic()-begin
        audits=[]
        if why=='closed':
            for prefix,name in ((p,r['decl']),rename(p,r,key)):
                if blocked():
                    raise SystemExit('paused')
                audits.append(_compile(prefix,name,body,address_gib=32))
            why='verified' if all(x['why']=='verified' for x in audits) else 'rejected'
        atomic(target,json.dumps(dict(key=key,why=why,goal=goal,seconds=sec,audits=audits)))
    rec=read(target)
    if (rec['key']!=key or (rec['why']=='verified')!=
        (len(rec['audits'])==2 and all(x['why']=='verified' for x in rec['audits']))):
        raise ValueError('inconsistent verification')
    return rec


if __name__=='__main__':
    from .control import start
    from .context_draws import support
    from .local_retrieval import panel
    from .lean_workers import LeanPool
    start()
    inputs,_=support()
    rows=panel('main')
    if [digest(r,p) for r,p in rows]!=[v['site'] for v in inputs['main']]:
        raise ValueError('drift')
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        from pathlib import Path
        from collections import Counter
        folder=Path(tmp)
        (folder/'checks').mkdir()
        test=[request(r,p,path) for r,p in rows[:48] for path in (['skip'],['constructor'],['simp'],['simp','rfl'])]
        with LeanPool(5) as pool:
            answers=list(pool.map(lambda j:run(j,folder),test))
        print(Counter(x['why'] for x in answers),sum(x['seconds'] for x in answers))
        print('unchanged',sum(x['goal']==r['goal'] for x,(r,p) in zip(answers[::4],rows)))
        for x,(r,p) in zip(answers[::4],rows):
            if x['why']=='open' and x['goal']!=r['goal']:
                print('difference',repr(x['goal'][:95]),repr(r['goal'][:95]))
                break
