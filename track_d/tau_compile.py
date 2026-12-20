"""E38. Rebuild one filtered closure per offline container, using temporary .oleans."""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from lean_corpus.docker_runner import command,cleanup,image,mount,limit_output
from .control import SHARED,start,blocked,atomic
from .data import REV,sha
from .dev import axiom_ok
from .tau_closure import HERE,INVENTORY,get,visit
from .tau_order import REV as TAU

SCREEN='d4da9326aefdc54462b0ec131bb3838a15e1a97fcc27e4ce06ec6e1f614bb0d6'


def plan():
    raw=(HERE/'screen.json').read_bytes()
    if sha(raw)!=SCREEN or json.loads(raw)['inventory']!=INVENTORY:
        raise ValueError('different sources')
    return json.loads(raw)


def prepare(tmp,meta,key):
    src=tmp/'src'
    script=['export LEAN_PATH=/tmp:$LEAN_PATH']
    order=visit(key,meta['entries'])
    if order!=meta['plans'][key] or len(order)!=2:
        raise ValueError('closure changed')
    names=[]
    for mod in order:
        rec=meta['entries'][mod]
        text=get(rec)
        rel=Path(rec['path'])
        if str(rel)[:-5].replace('/','.')!=mod:
            raise ValueError('module mismatch')
        if not all(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_'.]*",n) for n in rec['names']):
            raise ValueError('unsafe name')
        names.extend(rec['names'])
        code=text+'\n'+''.join('set_option pp.fullNames true in\n#print axioms '+n+'\n' for n in rec['names'])
        (src/rel.parent).mkdir(parents=True,exist_ok=True)
        (src/rel).write_text(code)
        script.append('mkdir -p /tmp/'+str(rel.parent))
        script.append('/lean/bin/lean -j1 -R /source -o /tmp/'+str(rel.with_suffix('.olean'))+' /source/'+str(rel))
    if len(names)!=len(set(names)):
        raise ValueError('duplicate name within closure')
    return src,names,'\n'.join(script)


def inspect(meta,key,trial):
    if blocked():
        raise SystemExit('paused')
    project=SHARED/'lean/prover'
    libs=sorted(project.glob('.lake/packages/*/.lake/build/lib/lean'))
    if len(libs)!=8:
        raise ValueError('library layout')
    runtime=dict(runner='docker',memory_mb=32768,project_dir=str(project),lean_path=list(map(str,libs)))
    env=dict(toolchain='leanprover/lean4:v4.37.0-rc2')
    with tempfile.TemporaryDirectory(prefix='closure-') as path:
        tmp=Path(path)
        src,names,script=prepare(tmp,meta,key)
        cmd=command(env,runtime,tmp,'verify',names[0],90,32768,worker=True)
        index=cmd.index('--entrypoint=/usr/bin/prlimit')
        if cmd[index+1:]!=[image(),'--as=34359738368','--','/lean/bin/lean','-j1','--run','/checker/Inspect.lean','corpus-worker']:
            raise ValueError('adapter changed')
        cmd=cmd[:index]+mount(src,'/source')+cmd[index:index+4]+['/bin/sh','-eu','-c',script]
        identity=sha(json.dumps([SCREEN,key,trial,TAU,REV,runtime,env,image(),script,names,
                               sha(Path(__file__).read_bytes())]).encode())
        dest=HERE/f'{identity}.json'
        if dest.exists():
            return json.loads(dest.read_text())
        t=time.monotonic()
        with (tmp/'log').open('w+b') as f:
            rc=-1
            try:
                rc=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,
                                  timeout=95,preexec_fn=limit_output).returncode
            except subprocess.TimeoutExpired:
                pass
            finally:
                if rc:
                    cleanup(tmp)
            f.seek(0)
            log=f.read().decode(errors='replace')
        elapsed=time.monotonic()-t
    reports=re.findall(r"^'([^\n]+)' (?:does not depend on any axioms|depends on axioms: )",log,re.M)
    ok=rc==0 and Counter(names)==Counter(reports) and all(axiom_ok(log,n,rc) for n in names)
    result=dict(key=key,trial=trial,identity=identity,ok=ok,rc=rc,names=names,reports=reports,
                target=len(meta['entries'][key]['names']),seconds=elapsed,log=log)
    atomic(dest,json.dumps(result))
    return result


def run(stage):
    start()
    meta=plan()
    keys=sorted(meta['plans'])
    if stage=='pilot':
        tasks=[(keys[0],1)]
    elif stage=='all':
        if not inspect(meta,keys[0],1)['ok']:
            raise ValueError('pilot failed')
        tasks=[(k,n) for n in (1,2) for k in keys]
    else:
        raise ValueError('unknown stage')
    records=[]
    for k,n in tasks:
        r=inspect(meta,k,n)
        summary={a:v for a,v in r.items() if a!='log'}
        records.append(summary)
        print(k,n,r['ok'],r['rc'],len(r['reports']),len(r['names']),round(r['seconds'],3),flush=True)
        if not r['ok']:
            print(r['log'][:300],flush=True)
    atomic(HERE/f'{stage}.json',json.dumps(records,indent=2))


if __name__=='__main__':
    run(sys.argv[1])
