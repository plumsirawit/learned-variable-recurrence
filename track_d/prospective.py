"""E27 CPU-only prospective replication. Separate site, decoding and replay caches."""
from collections import Counter
import json
import sys

from .capacity_panel import PANEL, roots, unbalanced, controls, study, cold
from .capacity_report import read
from .control import ROOT, SHARED, start, atomic, blocked
from .data import sha, split_of, norm, MATHLIB
from .dev import panel, source_prefix
from .lean_workers import LeanPool
from .pretrain import selection, check, name, selected
from .replicate import generate
from .transition import audit, CACHE, mentions

OUT=ROOT/'prospective'
SEEDS=(29,41)
MODES=('repeat','narrow','broad')


def choose(quiet=False,*,next_panel=False):
    past={(r['file'],r['decl_line']) for r,p in panel(1312)+roots()}
    for d in ('replicate','direct'):
        past.update((r['file'],r['line']) for r in read(ROOT/d/'sites.json'))
    data=(SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if len(past)!=3104 or sha(data)!=read(ROOT/'data_summary.json')['dev_sha']:
        raise ValueError('support drift')
    all_rows=list(map(json.loads,data.splitlines()))
    key=lambda r:(r['file'],r['decl_line'])
    seen={norm(r['goal']) for r in all_rows if key(r) in past}
    rows=[]
    counts=Counter()
    for r in sorted(all_rows,key=lambda r:sha(('E27/'+json.dumps(r,sort_keys=True)).encode())):
        if blocked():
            raise SystemExit('paused')
        rel=r['file']
        if split_of(rel)!='dev' or not rel.startswith('Mathlib/') or '..' in rel:
            raise ValueError('wrong split')
        goal=norm(r['goal'])
        if key(r) in past or goal in seen:
            counts['prior_or_duplicate']+=1
            continue
        lines=(MATHLIB/rel).read_text().splitlines(keepends=True)
        p=source_prefix(lines,r['decl_line']-1,r['decl'])
        if not p or unbalanced(r):
            counts['header']+=1
            continue
        seen.add(goal)
        rows.append((r,p))
    if len(rows)<1024 or len({key(r) for r,p in rows})!=len(rows):
        raise ValueError(('not enough sites',len(rows)))
    if next_panel:
        if len(rows)<1280:
            raise ValueError('insufficient untouched development sites')
        extra=rows[512:768]
    counts['remaining']=len(rows)-512
    rows=rows[:512]
    files={r['file'] for r,p in rows}
    counts.update(files=len(files),shared_files=len(files&{f for f,n in past}))
    manifest=[dict(file=r['file'],line=r['decl_line'],digest=sha(p.encode()),goal=sha(r['goal'].encode()))
              for r,p in rows]
    if not quiet:
        print(counts,sha(json.dumps(manifest).encode()),flush=True)
    if sha(json.dumps(manifest).encode())!='ba9ad08471c69122f7ee533bdf15cd89c8d70342fe369da267f4080e1d0adcd3':
        raise ValueError('site hash drift')
    path=OUT/'sites.json'
    if path.exists():
        if read(path)!=manifest:
            raise ValueError('panel drift')
    elif sys.argv[1:]!=['freeze']:
        raise ValueError('freeze first')
    else:
        OUT.mkdir(exist_ok=True)
        atomic(path,json.dumps(manifest))
    return extra if next_panel else rows


def follow(rows):
    folder=OUT/'finisher'
    folder.mkdir(exist_ok=True)
    def work(i):
        r,p=rows[i]
        path=folder/f'{i}.json'
        if not path.exists():
            rec=cold(p,r['decl'],'skip',True)
            atomic(path,json.dumps(rec))
        return read(path)
    with LeanPool(max_workers=6) as pool:
        return list(pool.map(work,range(len(rows))))


def plans(group,seed):
    if seed not in SEEDS:
        raise ValueError('unknown seed')
    if group=='selected':
        runs={}
        for spec in selected(seed,selection()['chosen']):
            check(spec)
            runs[spec[0]+'-'+spec[1]]=name(*spec)
        return runs
    if group=='tailrate':
        from . import tail_fit as joint
        modes=joint.ARMS
    elif group=='exposure':
        from . import long_fit as joint
        modes=joint.ARMS
    elif group=='kernel':
        from . import kernel_fit as joint
        modes=joint.MODES
    elif group in ('joint','long'):
        from . import joint_fit as joint
        modes=('long',) if group=='long' else MODES
    else:
        raise ValueError('group')
    meta,data=joint.inputs(seed,'cpu')
    del data
    runs={}
    sizes=('pilot',) if group=='long' else ('pilot','large')
    for size in sizes:
        for mode in modes:
            joint.check(size,seed,mode,meta)
            runs[size+'-'+mode]=joint.name(size,seed,mode)
    return runs


def run(rows,arg):
    tag='prospective-'+arg
    if arg=='controls':
        slates=[controls(r,i) for i,(r,p) in enumerate(rows)]
        follow(rows)
    else:
        group,seed=arg.split('-')
        slates=[{} for r in rows]
        from .cpu_decode import launch
        runs=plans(group,int(seed))
        launch(list(runs.values()),'prospective')
        for label,model in runs.items():
            predictions=generate(model,rows,list(range(len(rows))),output=OUT)
            receipt=read(OUT/(model+'.cpu.json'))
            if receipt['mode']!='prospective' or receipt['hash']!=sha(json.dumps(predictions).encode()):
                raise ValueError('parallel prediction mismatch')
            for i,s in enumerate(slates):
                s[label]=predictions[i][0][0]
    removed=Counter()
    for (r,p),s in zip(rows,slates,strict=True):
        for label,tac in s.items():
            if mentions(r['decl'],tac):
                s[label]=''
                removed[label]+=1
    meta=dict(removed=removed,slates=sha(json.dumps(slates).encode()))
    path=OUT/(arg+'.json')
    if path.exists() and read(path)!=meta:
        raise ValueError('predictions drift')
    atomic(path,json.dumps(meta))
    if not (PANEL/tag/'summary.json').exists():
        study(rows,tag,slates)
    if not (CACHE/(tag+'.json')).exists():
        audit(tag,rows)


if __name__=='__main__':
    start()
    rows=choose()
    for arg in sys.argv[1:]:
        if arg!='freeze':
            run(rows,arg)
