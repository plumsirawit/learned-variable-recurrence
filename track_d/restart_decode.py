"""Decode both branches under one isolated ticket per E20 confirmation seed."""
import json
import sys
from .capacity import remaining
from .control import ROOT, start, atomic
from .data import sha
from .decode import main as decode
from .pretrain import selection, selected, check, name, OUT as PRE, read
from .restarts import OUT, support

SEEDS=(29,41)
DRAWS=(20261223,20261230)


def label(spec,j):
    size,arm,seed,rate=spec
    return f'{size}-{arm}-{seed}-{j}'


def plans(seed):
    if seed not in SEEDS:
        raise ValueError('unknown seed')
    sel=selection()
    if sel!=read(PRE/'selection.json'):
        raise ValueError('changed rates')
    for spec in selected(seed,sel['chosen']):
        check(spec)
        for j,base in enumerate(DRAWS):
            yield label(spec,j),name(*spec),base


def rows():
    tasks,_=support()
    return {k:(r,p) for k,(i,r,p,o) in tasks.items()},list(tasks)


def generated(tag,tasks):
    seed=int(tag.split('-')[2])
    if tag.split('-')[1] in ('T','C'):
        trials=plans(seed)
    else:
        from .curriculum_draws import plans as extended
        trials=extended(seed,int(tag.split('-')[3]))
    _,run,base=next(z for z in trials if z[0]==tag)
    return read_batches(tag,tasks,run,base,OUT)


def read_batches(tag,tasks,run,base,folder):
    checkpoint=sha((ROOT/run/'last.pt').read_bytes())
    keys=list(tasks)
    result={}
    stats=dict(gen_s=0.,cpu_s=0.,tokens=0,positions=0,peak=0)
    for off in range(0,len(keys),8):
        group=keys[off:off+8]
        goals=[tasks[k][1]['goal'] for k in group]
        key=sha(json.dumps([tag,checkpoint,goals,base+off]).encode())
        batch=read(folder/tag/f'batch-{off}.json')
        if (batch['key']!=key or batch['checkpoint']!=checkpoint or batch['ids']!=group or
            batch['seed']!=base+off or batch['run']!=run or batch['arm']!=tag):
            raise ValueError('draw mismatch')
        for k,goal,item in zip(group,goals,batch['outputs'],strict=True):
            if item['goal_sha256']!=sha(goal.encode()) or len(item['steps'])!=8:
                raise ValueError('goal mismatch')
            result[k]=[s['text'] for s in item['steps']]
            stats['tokens']+=sum(s['tokens'] for s in item['steps'])
        for k in ('gen_s','cpu_s','positions'):
            stats[k]+=batch[k]
        stats['peak']=max(stats['peak'],batch['peak_bytes'])
    return result,stats


if __name__=='__main__':
    start()
    seed=int(sys.argv[1].removeprefix('restart-'))
    trials=list(plans(seed))
    decode(trials,budget=min(remaining(),1500),support_fn=rows,output=OUT)
    atomic(OUT/f'{seed}.done',json.dumps(trials))
