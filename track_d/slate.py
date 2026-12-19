"""E9. Content-addressed verification shared across policies, full slot bookkeeping."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import resource
import sys
import time

from .cleanup import POST, allowed
from .control import ROOT, atomic, start, blocked
from .data import sha
from .dev import _compile
from .expanded import OUT as WIDE
from .incremental import index
from .scale_panel import roots, OUT as PANEL

OUT=ROOT/'diversity'
FIXED=('skip','simp','ext','rfl','omega','linarith','ring','fun_prop')
CHEAP=('fixed','lexical','expanded')
NEURAL=('char-T','char-J','wide-T','wide-J')


def support():
    rows=roots()
    base=json.loads((PANEL/'base/summary.json').read_text())['solved']
    ids=[i for i in range(len(rows)) if i not in base]
    if len(ids)!=453:
        raise ValueError('support drift')
    return rows,ids


def inputs(arm,rows,ids):
    if arm in NEURAL:
        result={}
        for off in range(0,len(ids),8):
            group=ids[off:off+8]
            payload=json.loads((OUT/f'{arm}/batch-{off}.json').read_text())
            if payload['arm']!=arm or payload['seed']!=20261220+off or payload['ids']!=group:
                raise ValueError('bad generation')
            for i,actions in zip(group,payload['outputs'],strict=True):
                if actions['goal_sha256']!=sha(rows[i][0]['goal'].encode()):
                    raise ValueError('goal mismatch')
                result[i]=[r['text'] for r in actions['steps']]
        return result
    if arm=='fixed':
        return dict.fromkeys(ids,list(FIXED))
    if arm=='lexical':
        return {i:[a for a,n in json.loads((PANEL/f'lexical/proposal-{i}.json').read_text())['actions']]
                for i in ids}
    if arm!='expanded':
        raise ValueError(arm)
    retrieve=index(WIDE)
    result={}
    for i in ids:
        if blocked():
            raise SystemExit('interrupted')
        result[i]=[a for a,n in retrieve(rows[i][0],i)]
    return result


def record(key,row,prefix,tac):
    path=OUT/f'checks/{key}.json'
    if not path.exists():
        if not allowed(tac,row['decl']):
            first=dict(why='unsupported',seconds=0.)
        else:
            first=_compile(prefix,row['decl'],tac+POST,address_gib=32)
        again=None
        if first['why']=='verified':
            if blocked():
                return
            again=_compile(prefix,row['decl'],tac+POST,address_gib=32)
        why='replay_failed' if again and again['why']!='verified' else first['why']
        atomic(path,json.dumps(dict(key=key,first=first,again=again,why=why)))
    r=json.loads(path.read_text())
    if r['key']!=key:
        raise ValueError('stale check')
    if r['why']=='verified' and (r['again'] or {}).get('why')!='verified':
        raise ValueError('missing replay')
    return r


def run(arm,rows,ids,propose=inputs):
    begin=time.monotonic()
    cpu=time.process_time()
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    folder=OUT/arm
    folder.mkdir(exist_ok=True)
    path=folder/'slots.json'
    if path.exists():
        return
    actions=propose(arm,rows,ids)
    setup=time.monotonic()-begin
    jobs={}
    keys={}
    for i in ids:
        row,prefix=rows[i]
        context=sha(json.dumps([row,prefix,POST,32]).encode())
        keys[i]=[]
        if len(actions[i])!=8:
            raise ValueError('short slate')
        for tac in actions[i]:
            key=sha(json.dumps([context,tac]).encode())
            jobs[key]=(row,prefix,tac)
            keys[i].append(key)

    def check(key):
        if blocked():
            return
        return record(key,*jobs[key])

    with ThreadPoolExecutor(max_workers=4) as executor:
        data=dict(zip(jobs,executor.map(check,jobs),strict=True))
    if None in data.values():
        raise SystemExit('paused')
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    costs=dict(setup_s=setup,wall_s=time.monotonic()-begin,
               cpu_s=time.process_time()-cpu+after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)
    solved={k:[i for i in ids if any(data[key]['why']=='verified' for key in keys[i][:k])]
            for k in (1,2,4,8)}
    repeated=[data[key] for i in ids for key in keys[i]]
    stats=dict(arm=arm,unique=len(data),slots=len(repeated),solved=solved,costs=costs,
               why=Counter(r['why'] for r in repeated),
               check_s=sum(r['first']['seconds'] for r in repeated),
               replay_s=sum(r['again']['seconds'] for r in repeated if r['again']))
    atomic(path,json.dumps(dict(stats=stats,keys=keys,actions=actions)))
    print(arm,stats['why'],{k:len(v) for k,v in solved.items()},costs,flush=True)


if __name__=='__main__':
    start()
    rows,ids=support()
    (OUT/'checks').mkdir(exist_ok=True,parents=True)
    for name in sys.argv[1:] or CHEAP:
        if name not in CHEAP+NEURAL:
            raise ValueError('unknown arm')
        run(name,rows,ids)
