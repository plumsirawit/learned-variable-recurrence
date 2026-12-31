"""E57. Generate only after common symbolic failures, from E53 state-only models."""
import json
import sys
import time
from .capacity import PARAMS,usage,remaining
from .control import ROOT,start,atomic,END
from .decode import main as decode
from .long_fit import name as trained,check,OUT as FIT,DIGEST
from .restarts import read,digest
from .search_draw import costs,alphabet

OUT=ROOT/'deferred'


def spec(size,seed,mode,wave):
    run=trained(size,seed,mode)
    if wave not in (0,1,2):
        raise ValueError('unknown wave')
    return f'defer-{size}-{seed}-{mode}-{wave}',run,5700000+seed*10000+wave*2000


def validate(size,seed,mode):
    run=trained(size,seed,mode)
    if (FIT/(run+'.done')).read_text()!=DIGEST[seed]:
        raise ValueError('unreceipted policy')
    check(size,seed,mode,read(FIT/f'{seed}.json'))


def prompts(states):
    return {k:dict(goal=v['frontier'][0][-1],node=digest(v['frontier'][0]))
            for k,v in states.items() if v['frontier']}


def samples(size,seed,mode,wave,states):
    plan=spec(size,seed,mode,wave)
    label=plan[0]
    items=prompts(states)
    if (read(OUT/(label+'.done'))!=list(plan) or
        list(read(OUT/(label+'-inputs.json')).items())!=list(items.items())):
        raise ValueError('generation frontier changed')
    tasks={k:(k,dict(goal=r['goal']),'','') for k,r in items.items()}
    return costs(OUT,plan,tasks,size,alphabet())


def main(job):
    start()
    _,size,s,mode,w=job.split('-')
    seed=int(s)
    plan=spec(size,seed,mode,int(w))
    if plan[0]!=job:
        raise ValueError('unknown job')
    used=sum(v['gpu_h']*3600+2 for v in usage() if v['name'].startswith('d1-medium-defer-'))
    if min(5400-used,remaining(),END-time.time()-300)<550:
        raise SystemExit('budget or deadline')
    validate(size,seed,mode)
    data=read(OUT/(job+'-inputs.json'))
    if not 0<len(data)<=1024:
        raise ValueError('invalid slate')
    tasks={k:({'goal':v['goal']},'') for k,v in data.items()}
    decode([plan],budget=480,support_fn=lambda:(tasks,list(tasks)),output=OUT)
    atomic(OUT/(job+'.done'),json.dumps(plan))


if __name__=='__main__':
    main(sys.argv[1])
