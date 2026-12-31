"""E30. E24 streams and scripts for all completed E23 and E29b policies."""
import json
import sys
from functools import lru_cache
from . import joint_fit, kernel_fit
from .capacity import remaining
from .control import start,atomic
from .decode import main as decode
from .restart_decode import SEEDS,DRAWS,rows
from .restarts import OUT,read


def specs():
    for mode in ('repeat','narrow','broad','fixed','expanded','long'):
        for size in ('pilot','large'):
            if size!='large' or mode!='long':
                yield size,mode


@lru_cache(maxsize=4)
def plans(seed,j):
    if seed not in SEEDS or j not in (0,1):
        raise ValueError('unsupported stream')
    trials=[]
    for size,mode in specs():
        group='long' if mode=='long' else size
        module=kernel_fit if mode in kernel_fit.MODES else joint_fit
        meta=read(module.OUT/f'{seed}.json')
        family='kernel' if module is kernel_fit else 'joint'
        if (module.OUT/f'{family}-{group}-{seed}.eval').read_text()!=meta['sha256']:
            raise ValueError('evaluation incomplete')
        module.check(size,seed,mode,meta)
        trials.append((f'{size}-{mode}-{seed}-{j}',module.name(size,seed,mode),DRAWS[j]))
    return tuple(trials)


if __name__=='__main__':
    start()
    if sys.argv[1]=='list':
        for trial in plans(int(sys.argv[2]),int(sys.argv[3])):
            print(trial[0])
    else:
        key=sys.argv[1]
        _,seed,j=key.split('-')
        trials=plans(int(seed),int(j))
        decode(trials,budget=min(remaining(),1500),support_fn=rows,output=OUT)
        atomic(OUT/f'{key}.done',json.dumps(trials))
