"""E18. Text screen, then bounded local-port checks entirely inside Docker."""
from collections import Counter,defaultdict
import json
import re
import sys
import time
from lean_corpus.docker_runner import image
from lean_corpus.lean import implementation_hash
from lean_corpus.schema import read_tables,validate
from lean_corpus.verify import check_problem,check_proof
from lean_corpus.worker import STATS,close_all

from .acquire_external import DEST
from .control import SHARED,ROOT,start,atomic,blocked
from .data import REV,sha
from .external import HINT,DECL,ADMIT,BLOCK
from .external_sizes import length

OUT=DEST/'port-pilot'
REJECT=re.compile(r'(?i)\b(?:unsafe|macro\w*|syntax|run_\w+|eval|elab\w*|import|theorem|'
                  r'lemma|def|class|instance|open|export|local|namespace|section|end|'
                  r'opaque|native\w*|partial|set_option|axiom\w*|initialize|builtin\w*|'
                  r'IO|System|Meta|Lean|deriving|attribute|mutual|private|noncomputable|'
                  r'where|do|sorry\w*|admit|termination_by|decreasing_by)\b|--|/-|-/|["`#$]|[\x00-\x09\x0b-\x1f]')
BINS=[512,2048,8192]


def port(p,t,chars):
    src=p['formal_statement']
    decl=DECL.search(src)
    proof=t['formal_proof']
    if (not decl or decl[1]!=p['target_name'] or len(src)+len(proof)>8200 or
            not src.endswith('by sorry') or not proof.startswith('by') or
            t['verification_status']!='unverified'):
        return 'format'
    header=src[decl.start():].strip()
    if not re.match(r'(?:theorem|lemma)\s+[\w\'₀-₉]+\s',header):
        return 'name'
    body=header.split(None,1)[1][:-len('by sorry')]+' '+proof
    if ADMIT.search(proof) or REJECT.search(body) or BLOCK.search(body):
        return 'excluded'
    prefix=['import Mathlib']
    for line in src[:decl.start()].splitlines():
        line=line.strip()
        if line in ('','import Mathlib','set_option maxHeartbeats 0'):
            continue
        if line=='import Aesop' or re.fullmatch(r'open (?:scoped )?[\w.\' ]{1,160}',line):
            prefix.append(line)
        else:
            return 'preamble'
    statement='\n'.join(prefix)+'\n'+header
    n=length(statement[:-len('by sorry')]+proof,chars)+1
    if n>BINS[-1]:
        return 'long'
    return dict(ident=t['id'],problem=p['id'],statement=statement,term=proof,name=decl[1],
                n=n,cap=next(k for k in BINS if n<=k),original=sha(src.encode()))


def prepare():
    OUT.mkdir(exist_ok=True)
    chars=set(json.loads((ROOT/'alphabet.json').read_text())['symbols'])
    plan=[]
    summary={}
    for label in HINT:
        table=read_tables(DEST/('survey-fences' if label=='SFT_dataset_v2' else 'survey-v2')/label)
        validate(table)
        ps={p['id']:p for p in table['problems']}
        seen=set()
        counts=Counter()
        for i,t in enumerate(sorted(table['proofs'],key=lambda r:sha(r['id'].encode()))):
            if i%256==0 and blocked():
                raise SystemExit('paused')
            p=ps[t['problem_id']]
            sample=port(p,t,chars)
            if isinstance(sample,str):
                counts[sample]+=1
                continue
            if p['id'] in seen:
                counts['repeated_problem']+=1
                continue
            seen.add(p['id'])
            key=str(sample['cap'])
            counts[key]+=1
            if counts[key]<=32:
                plan.append(dict(source=label,**sample))
        summary[label]=counts
    raw=json.dumps(plan,sort_keys=True)
    path=OUT/'plan.json'
    if path.exists() and path.read_text()!=raw:
        raise ValueError('plan drift')
    atomic(path,raw)
    meta=dict(eligible=summary,n=len(plan),plan_sha=sha(raw.encode()),mathlib=REV)
    atomic(OUT/'manifest.json',json.dumps(meta,indent=2))
    print(meta)


PLAN='993bc0aaeb83ad27832073fd015a6bd74152bc9cc8683aa4e6d13769e0d63b29'


def inspect_case(item,cold):
    if blocked():
        raise SystemExit('paused')
    project=SHARED/'lean/prover'
    libs=sorted(project.glob('.lake/packages/*/.lake/build/lib/lean'))
    if len(libs)!=8:
        raise ValueError('library drift')
    env=dict(toolchain='leanprover/lean4:v4.37.0-rc2',port_mathlib=REV,resolved=True)
    runtime=dict(runner='docker' if cold else 'docker-worker',project_dir=str(project),
                 memory_mb=32768,worker_max_cases=192,lean_path=list(map(str,libs)))
    folder=OUT/('cold' if cold else 'worker')
    folder.mkdir(exist_ok=True)
    ident=item['ident']
    path=folder/(ident+'.json')
    key=sha(json.dumps([item,env,runtime,image(),implementation_hash()]).encode())
    if not path.exists():
        t=time.monotonic()
        problem=dict(id=item['problem'],formal_statement=item['statement'],target_name=item['name'])
        base=check_problem(problem,env,runtime)
        setup=time.monotonic()-t
        if blocked():
            raise SystemExit('stopped')
        check=check_proof(problem,dict(formal_proof=item['term']),env,runtime,base)
        for rec in (base,check):
            if rec['reason'] in ('isolation_unavailable','infrastructure_failure',
                                 'invalid_resource_configuration','toolchain_unavailable',
                                 'inspection_protocol_failure','checker_startup_or_process_failure'):
                raise RuntimeError((ident,rec['reason'],rec.get('detail','')[:300]))
        atomic(path,json.dumps(dict(key=key,base=base,check=check,header_s=setup,wall_s=time.monotonic()-t)))
    rec=json.loads(path.read_text())
    if rec['key']!=key:
        raise ValueError('stale record')
    return dict(id=ident,cap=item['cap'],source=item['source'],n=item['n'],
                header_s=rec['header_s'],wall_s=rec['wall_s'],base=rec['base']['status'],
                status=rec['check']['status'],reason=rec['check']['reason'])


def evaluate(cold):
    raw=(OUT/'plan.json').read_bytes()
    if sha(raw)!=PLAN:
        raise ValueError('manifest drift')
    data=json.loads(raw)
    if len(data)!=256 or len({r['ident'] for r in data})!=256:
        raise ValueError('sample drift')
    if cold:
        ready=json.loads((OUT/'worker-results.json').read_text())
        if ready['plan']!=PLAN or len(ready['records'])!=len(data):
            raise ValueError('incomplete')
        wins={r['id'] for r in ready['records'] if r['status']=='valid'}
        counts=Counter()
        selected=[]
        for row in data:
            k=row['source'],row['cap']
            if row['ident'] in wins and counts[k]<2:
                selected.append(row)
                counts[k]+=1
        data=selected
    # Keep the selected support fixed. Group execution by source and import header.
    data.sort(key=lambda r:(r['source'],'import Aesop' in r['statement'],r['cap'],r['ident']))
    results=[]
    grouped=defaultdict(Counter)
    previous=None
    try:
        for i,row in enumerate(data):
            if row['source']!=previous:
                close_all()
                previous=row['source']
            rec=inspect_case(row,cold)
            results.append(rec)
            k=row['source']+'-'+str(row['cap'])
            grouped[k][rec['reason']]+=1
            if i%16==0 or cold:
                print(i,k,rec['status'],round(rec['wall_s'],2),flush=True)
    finally:
        close_all()
    out=OUT/('cold-results.json' if cold else 'worker-results.json')
    atomic(out,json.dumps(dict(records=results,grouped=grouped,stats=STATS,plan=PLAN,image=image(),
                              helper=implementation_hash()),indent=2))
    print(grouped,flush=True)


if __name__=='__main__':
    start()
    if sys.argv[1:]==['prepare']:
        prepare()
    elif sys.argv[1:] in (['worker'],['cold']):
        evaluate(sys.argv[1]=='cold')
    else:
        raise SystemExit('specify prepare, worker or cold')
