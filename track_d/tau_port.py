"""D1-E22. Local port checks on two reviewed dependency leaves. Quarantine only."""
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

from lean_corpus.docker_runner import command, cleanup, image, limit_output
from .control import SHARED, start, blocked, atomic
from .data import REV, sha
from .dev import axiom_ok
from .tau_sample import OUT, REV as TAU

FILES = {
    'TauCeti/Order/Sum/Order.lean':('4a8e0a54d408a139a2a75e8098c8edaab26191bb2ed0e795a01726a2b2531986',9),
    'TauCeti/Order/Filter/Germ/RingHom.lean':('806c3b4c59dd1784a736cf9858c0b66edb0bd75a89ccff0cc3b423fe8e650403',3),
}
DEST = OUT.parent/'tau-port'


def source(r):
    digest,n = FILES[r['path']]
    if not re.fullmatch('[a-f0-9]{40}',r['blob']):
        raise ValueError('blob name')
    raw = (OUT/(r['blob']+'.blob')).read_bytes()
    if sha(raw)!=digest or r['sha256']!=digest:
        raise ValueError('unexpected source')
    text = raw.decode()
    scope, = re.findall(r'^namespace (\w+)$',text,re.M)
    names = [scope+'.'+s for s in re.findall(r'^(?:theorem|lemma) (\w+)',text,re.M)]
    if len(set(names))!=n or len(names)!=n or 'import TauCeti' in text:
        raise ValueError('unexpected declarations')
    return text,names


def inspect(r,attempt):
    text,names = source(r)
    return inspect_source(r,attempt,text,names,DEST)


def inspect_source(r,attempt,text,names,folder):
    if sha(text.encode())!=r['sha256'] or not names or not all(re.fullmatch(r"[\w.']+",s) for s in names):
        raise ValueError('source drift or malformed query')
    code = text+'\n'+''.join('set_option pp.fullNames true in\n#print axioms '+s+'\n' for s in names)
    project = SHARED/'lean/prover'
    libs = sorted(project.glob('.lake/packages/*/.lake/build/lib/lean'))
    if len(libs)!=8:
        raise ValueError('library drift')
    runtime = dict(runner='docker',memory_mb=32768,project_dir=str(project),lean_path=list(map(str,libs)))
    env = dict(toolchain='leanprover/lean4:v4.37.0-rc2')
    key = sha(json.dumps([code,TAU,REV,image(),env,runtime,attempt]).encode())
    path = folder/(key+'.json')
    if path.exists():
        return json.loads(path.read_text())
    t = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='tau-') as d:
        tmp = Path(d)
        (tmp/'Task.lean').write_text(code)
        cmd = command(env,runtime,tmp,'verify',names[0],90,32768)
        if cmd[-6:]!=['-j1','--run','/checker/Inspect.lean','/input/Task.lean','verify',names[0]]:
            raise ValueError('unexpected configuration')
        with (tmp/'log').open('w+b') as f:
            rc = -1
            try:
                rc = subprocess.run(cmd[:-5]+['/input/Task.lean'],stdin=subprocess.DEVNULL,
                                    stdout=f,stderr=subprocess.STDOUT,timeout=95,
                                    preexec_fn=limit_output).returncode
            except subprocess.TimeoutExpired:
                pass
            finally:
                if rc:
                    cleanup(tmp)
            f.seek(0)
            log = f.read((1<<20)+1).decode(errors='strict')
        if rc in (125,126,127) or len(log.encode())>1<<20:
            raise RuntimeError('container failure or log limit')
        valid = [s for s in names if axiom_ok(log,s,rc)]
        result = dict(key=key,path=r['path'],original_sha=r['sha256'],local_sha=sha(code.encode()),
                      rev=TAU,mathlib=REV,env=env,container=image(),seconds=time.monotonic()-t,
                      attempt=attempt,names=names,valid=valid,rc=rc,log=log)
        atomic(path,json.dumps(result))
        return result


if __name__=='__main__':
    start()
    DEST.mkdir(exist_ok=True)
    meta=json.loads((OUT/'summary.json').read_text())
    files=[r for r in meta['files'] if r['path'] in FILES]
    if meta['revision']!=TAU or len(files)!=2 or len({r['path'] for r in files})!=2:
        raise ValueError('manifest drift')
    summary=[]
    for r in files:
        row=[]
        for i in (1,2):
            if blocked():
                raise SystemExit('stopped')
            a=inspect(r,i)
            row.append(a)
            print(r['path'],i,a['rc'],len(a['valid']),round(a['seconds'],2),flush=True)
            if a['rc'] or not a['valid']:
                break
        verified=sorted(set(row[0]['valid']).intersection(row[-1]['valid'])) if len(row)==2 else []
        summary.append(dict(path=r['path'],verified=verified,attempts=[a['key'] for a in row]))
    atomic(DEST/'summary.json',json.dumps(summary,indent=2))
