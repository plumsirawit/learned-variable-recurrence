"""Native file-mode confirmation of E18 worker successes in fresh offline containers."""
from collections import Counter
import json
import sys
import subprocess
import tempfile
import time
from pathlib import Path

from lean_corpus.docker_runner import command, cleanup, image, limit_output
from .control import SHARED, start, atomic, blocked
from .data import REV, sha
from .dev import axiom_ok
from .port_pilot import OUT, PLAN


def confirm(item,full=False):
    project=SHARED/'lean/prover'
    libs=sorted(project.glob('.lake/packages/*/.lake/build/lib/lean'))
    if len(libs)!=8:
        raise ValueError('library drift')
    runtime=dict(runner='docker',memory_mb=32768,project_dir=str(project),lean_path=list(map(str,libs)))
    env=dict(toolchain='leanprover/lean4:v4.37.0-rc2')
    name=item['name']
    src=item['statement']
    if not src.endswith('by sorry') or src.count('by sorry')!=1:
        raise ValueError('ambiguous task')
    prefix='set_option pp.fullNames true in\n' if full else ''
    code=src.removesuffix('by sorry')+item['term']+'\n'+prefix+'#print axioms '+name+'\n'
    key=sha(json.dumps([code,REV,image(),env,runtime]).encode())
    path=OUT/('fullnames' if full else 'native')/(item['ident']+'.json')
    if not path.exists():
        t=time.monotonic()
        with tempfile.TemporaryDirectory(prefix='confirm-') as d:
            tmp=Path(d)
            (tmp/'Task.lean').write_text(code)
            cmd=command(env,runtime,tmp,'verify',name,60,32768)
            if cmd[-6:]!=['-j1','--run','/checker/Inspect.lean','/input/Task.lean','verify',name]:
                raise ValueError('unexpected launch configuration')
            cmd=cmd[:-5]+['/input/Task.lean']
            finished=False
            with (tmp/'log').open('w+b') as f:
                try:
                    proc=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,
                                        timeout=65,preexec_fn=limit_output)
                    finished=proc.returncode==0
                    rc=proc.returncode
                except subprocess.TimeoutExpired:
                    rc=-1
                finally:
                    if not finished:
                        cleanup(tmp)
                f.seek(0)
                data=f.read((1<<20)+1)
            if rc in (125,126,127):
                raise RuntimeError('container launch failure')
            log=data.decode(errors='replace')
            ok=len(data)<=1<<20 and axiom_ok(log,name,rc)
            atomic(path,json.dumps(dict(key=key,status='valid' if ok else 'rejected',
                                        rc=rc,tail=log[-350:],seconds=time.monotonic()-t)))
    rec=json.loads(path.read_text())
    if rec['key']!=key:
        raise ValueError('cache drift')
    return rec


def main():
    start()
    raw=(OUT/'plan.json').read_bytes()
    if sha(raw)!=PLAN:
        raise ValueError('changed inputs')
    full=sys.argv[1:]==['fullnames']
    (OUT/'native').mkdir(exist_ok=True)
    if full:
        (OUT/'fullnames').mkdir(exist_ok=True)
    def winners(stage):
        r=json.loads((OUT/(stage+'-results.json')).read_text())
        if r['plan']!=PLAN or r['image']!=image():
            raise ValueError('changed runtime')
        return {x['id'] for x in r['records'] if x['status']=='valid'}
    wins=winners('worker')
    cold=winners('cold')
    if (len(wins),len(cold),len(wins&cold))!=(151,16,16):
        raise ValueError('unexpected counts')
    data=[]
    for item in json.loads(raw):
        if blocked():
            raise SystemExit('paused')
        if item['ident'] in wins:
            rec=confirm(item)
            if full:
                if rec['status']=='valid':
                    continue
                if rec['rc']!=0 or 'depends on axioms: [propext, choice, Quot.sound]' not in rec['tail']:
                    raise ValueError('unexpected failure')
                rec=confirm(item,True)
            data.append(dict(id=item['ident'],cold=item['ident'] in cold,source=item['source'],
                             status=rec['status'],seconds=rec['seconds'],cap=item['cap']))
            if len(data)%16==0 or rec['status']!='valid':
                print(len(data),rec['status'],rec['rc'],flush=True)
    if len(data)!=(5 if full else 151):
        raise ValueError('incomplete')
    summary=dict(counts=Counter(r['status'] for r in data),seconds=sum(r['seconds'] for r in data),
                 cold=Counter(r['status'] for r in data if r['cold']))
    atomic(OUT/('fullnames-results.json' if full else 'native-results.json'),json.dumps(dict(summary=summary,rows=data),indent=2))
    print(summary)


if __name__=='__main__':
    main()
