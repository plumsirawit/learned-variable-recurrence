"""E16 compare independent local and isolated checking of the same scalar ports."""
from collections import Counter
import json
import time
import sys

from lean_corpus.docker_runner import image
from lean_corpus.lean import implementation_hash
from lean_corpus.verify import check_problem, check_proof
from .acquire_external import DEST
from .control import SHARED, atomic, blocked, start
from .data import sha, REV
from .scalar import task, OUT

from lean_corpus.worker import STATS, close_all


def select(full=False):
    counts=Counter()
    seen = set()
    for label in ['Lean-Workbook','NuminaMath-LEAN']:
        records = json.loads((DEST/'survey-v2'/label/'scalar.json').read_text())
        for ident, _, name, expr, tac in sorted(records):
            prefix, action = task(name,expr,tac)
            item = json.loads((OUT/label/(ident+'.json')).read_text())
            if item['key']!=sha(json.dumps([ident,prefix,action,REV]).encode()):
                raise ValueError('local version drift')
            verified = item['first']['why']=='verified' and (item['again'] or {}).get('why')=='verified'
            group = label,verified
            # Two lowest distinct IDs in each nonempty source/outcome stratum.
            if ident in seen or (not full and counts[group]>=2):
                continue
            seen.add(ident)
            counts[group]+=1
            yield dict(label=label,ident=ident,name=name,prefix=prefix,action=action,local=verified)


def run(worker=False,full=False):
    start()
    result_dir = DEST/('docker-worker-port' if worker else 'docker-port-v2')
    if full:
        result_dir = DEST/'docker-worker-full'
    result_dir.mkdir(exist_ok=True)
    project=SHARED/'lean/prover'
    libs=sorted(project.glob('.lake/packages/*/.lake/build/lib/lean'))
    if len(libs)!=8:
        raise ValueError('library change')
    runtime=dict(runner='docker-worker' if worker else 'docker',memory_mb=32768,project_dir=str(project),lean_path=list(map(str,libs)))
    if worker:
        runtime['worker_max_cases']=192 if full else 64
    env=dict(resolved=True,toolchain='leanprover/lean4:v4.37.0-rc2',port_mathlib=REV)
    results=[]
    for row in select(full):
        if blocked():
            raise SystemExit('paused')
        key=sha(json.dumps([row,env,implementation_hash(),image(),runtime]).encode())
        path=result_dir/(row['ident']+'.json')
        if not path.exists():
            # proto target_info requires a literal 'by sorry' placeholder.
            if not row['prefix'].endswith('by\n  '):
                raise ValueError('unexpected suffix')
            problem=dict(id=row['ident'],target_name=row['name'],
                         formal_statement=row['prefix'].removesuffix('by\n  ')+'by sorry')
            t=time.monotonic()
            baseline=check_problem(problem,env,runtime)
            if blocked():
                raise SystemExit('paused')
            outcome=check_proof(problem,dict(formal_proof='by\n  '+row['action']),env,runtime,baseline)
            if not full and outcome['reason']=='problem_structural_invariant':
                raise RuntimeError('unexpected statement format')
            if outcome['status']=='inconclusive' and not (full and outcome['reason']=='problem_unsupported_syntax'):
                raise RuntimeError((outcome['reason'],outcome.get('detail','')[:250]))
            atomic(path,json.dumps(dict(key=key,baseline=baseline,outcome=outcome,wall_s=time.monotonic()-t)))
        rec=json.loads(path.read_text())
        if rec['key']!=key:
            raise ValueError('record drift')
        result=dict(id=row['ident'],local=row['local'],label=row['label'],wall_s=rec['wall_s'],
                    status=rec['outcome']['status'],reason=rec['outcome']['reason'])
        results.append(result)
        print(result,flush=True)
    if len(results)!=(323 if full else 6):
        raise ValueError('strata drift')
    if worker and not full:
        earlier=json.loads((DEST/'docker-port-v2/summary.json').read_text())['results']
        for r,s in zip(earlier,results,strict=True):
            if any(r[k]!=s[k] for k in ('id','local','status','reason')):
                raise ValueError('cold and worker verdicts disagree')
    atomic(result_dir/'summary.json',json.dumps(dict(results=results,image=image(),env=env,
                                                 stats=STATS,
                                                 helper=implementation_hash()),indent=2))


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['worker'],['full']):
            raise SystemExit('expected no argument, worker or full')
        run(bool(sys.argv[1:]),sys.argv[1:]==['full'])
    finally:
        close_all()
