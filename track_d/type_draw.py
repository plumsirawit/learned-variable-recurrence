"""E49. One paired eight-proposal evaluation with independent script reconstruction."""
import json
import sys
from .capacity import remaining
from .context_check import verify
from .context_draws import PANELS,FROZEN
from .control import start,atomic
from .decode import main as decode
from .restart_decode import DRAWS,read_batches
from .restarts import digest,read
from .type_adapt import checked,views,ARMS,OUT,TEXT,key

SIGNATURE=digest(FROZEN,TEXT)


def inputs():
    return views(),list(map(str,range(512)))


def tag(label,size,seed,arm,j):
    if label not in PANELS or j!=0:
        raise ValueError('wrong split or stream')
    return f'{label}-{key(size,seed,arm)}'


def plans(size,seed):
    return [(tag(label,size,seed,arm,0),checked(size,seed,arm),DRAWS[0])
            for arm in ARMS for label in PANELS]


def view(name,data):
    label,_,size,seed,arm=name.split('-')
    if name!=tag(label,size,int(seed),arm,0):
        raise ValueError('invalid plan')
    return {str(i):({'goal':z[arm]},'') for i,z in enumerate(data[label])}


def sample(job):
    start()
    _,size,s=job.split('-')
    if remaining()<550:
        raise SystemExit('insufficient room')
    batch=plans(size,int(s))
    decode(batch,budget=480,support_fn=inputs,output=OUT,view=view)
    atomic(OUT/(job+'.done'),json.dumps(batch))


def generated(label,size,seed,arm,j,data):
    plan=plans(size,seed)
    if read(OUT/f'typedraw-{size}-{seed}.done')!=[list(v) for v in plan]:
        raise ValueError('missing receipt')
    name=tag(label,size,seed,arm,j)
    _,run,base=next(p for p in plan if p[0]==name)
    tasks={k:(int(k),r,p,'') for k,(r,p) in view(name,data).items()}
    return read_batches(name,tasks,run,base,OUT)


if __name__=='__main__':
    if sys.argv[1]=='check':
        verify(sys.argv[2],int(sys.argv[3]),0,inputs_fn=inputs,arms=ARMS,output=OUT,
               signature=SIGNATURE,generate=generated,make_tag=tag)
    else:
        sample(sys.argv[1])
