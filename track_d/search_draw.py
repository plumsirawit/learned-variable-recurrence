"""E47. Bind root E46 slates and live child-node samples to exact prompts."""
import json
import sys
from .capacity import PARAMS,remaining,usage
from .chars import read as alphabet
from .context_draws import OUT as BASE,tag as root_tag,trials,support,PANELS
from .control import ROOT,start,atomic
from .data import sha
from .decode import main as decode
from .restart_decode import read_batches
from .restarts import read,digest
from .search_lean import OUT
from .search_tree import tag,prompts


def plan(arm,seed,wave):
    name=tag(arm,seed,wave)
    if arm not in PARAMS or not wave:
        raise ValueError('not a child')
    run=next(t[1] for t in trials(arm,seed,0) if t[0]==root_tag('main',arm,seed,'L',0))
    return name,run,4700000+seed*10000+wave*2000


def inputs(name):
    raw=read(OUT/(name+'-inputs.json'))
    return {k:({'goal':v['goal']},'') for k,v in raw.items()},list(raw)


def draw(job):
    start()
    _,arm,s,w=job.split('-')
    spec=plan(arm,int(s),int(w))
    name=spec[0]
    local=7200-sum(2+t['gpu_h']*3600 for t in usage() if t['name'].startswith('d1-medium-tree-'))
    if min(local,remaining())<550:
        raise SystemExit('insufficient guard')
    decode([spec],budget=480,support_fn=lambda:inputs(name),output=OUT)
    atomic(OUT/(job+'.done'),json.dumps(spec))


def costs(folder,spec,tasks,arm,a):
    name,run,seed=spec
    actions,_=read_batches(name,tasks,run,seed,folder)
    keys=list(tasks)
    result={}
    for off in range(0,len(keys),8):
        batch=read(folder/name/f'batch-{off}.json')
        group=keys[off:off+8]
        n=len(group)
        width=1+max(min(len(a.encode(tasks[k][1]['goal'])),384) for k in group)
        # Every slate repeats its prompt eight times. The last draw is not fed back.
        work=8*(width-1)+batch['positions']//n
        for k,z in zip(group,batch['outputs'],strict=True):
            result[k]=dict(slate=actions[k],tokens=sum(v['tokens'] for v in z['steps']),
                           positions=work,params=PARAMS[arm],gen_s=batch['gen_s']/n)
    return result


def read_samples(arm,seed,wave,states,rows,models):
    name=tag(arm,seed,wave)
    a=alphabet()
    if wave==0:
        result={}
        raw,keys=support()
        plans=trials(arm,seed,0)
        if read(BASE/f'contextdraw-{arm}-{seed}-0.done')!=[list(v) for v in plans]:
            raise ValueError('missing root receipt')
        for label in PANELS:
            spec=next(t for t in plans if t[0]==root_tag(label,arm,seed,'L',0))
            tasks={k:(int(k),dict(goal=v['context']+v['goal']),'','')
                   for k,v in zip(keys,raw[label],strict=True)}
            for k,v in costs(BASE,spec,tasks,arm,a).items():
                result[f'{label}-{k}']=v
        if list(result)!=list(rows):
            raise ValueError('missing root')
        # Measure retrieval for a serving-cost estimate even though E46 cached the prompts.
        for k,v in prompts(rows,states,models).items():
            label,i=k.split('-')
            item=raw[label][int(i)]
            if v['goal']!=item['context']+item['goal']:
                raise ValueError('root context mismatch')
            result[k]['context_s']=v['context_s']
        return result
    spec=plan(arm,seed,wave)
    if read(OUT/('tree-'+name+'.done'))!=list(spec):
        raise ValueError('missing receipt')
    raw=read(OUT/(name+'-inputs.json'))
    rebuilt=prompts(rows,states,models)
    if list(raw)!=list(rebuilt) or any((z['node'],z['goal'])!=(rebuilt[k]['node'],rebuilt[k]['goal']) for k,z in raw.items()):
        raise ValueError('frontier drift')
    tasks={k:(k,dict(goal=z['goal']),'','') for k,z in raw.items()}
    return {k:dict(v,context_s=raw[k]['context_s']) for k,v in costs(OUT,spec,tasks,arm,a).items()}


if __name__=='__main__':
    draw(sys.argv[1])
